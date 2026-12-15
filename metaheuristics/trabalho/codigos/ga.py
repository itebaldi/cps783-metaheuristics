"""Genetic algorithm (GA) with a greedy decoder and three search phases.

Article: Section 7 (sec:populacional), "Metaheurística Populacional",
Algorithm 4 (alg:ga) and Figures 6 (fig:ga-cromossomo) and 7
(fig:ga-operadores).

A chromosome specifies the order of the customers and their favourite
facilities. The greedy decoder gives eligible favourites a score bonus.
The population evolves by elitism, tournament selection, order crossover,
mutation and random immigrants. As the time budget is consumed, the
parameters move from exploration to intensification.

Correspondence with the article
-------------------------------
- ``Cromossomo`` encodes the order and favourites (Figure 6a).
  ``Individuo`` pairs it with its decoded cost, and ``SEM_FAVORITA``
  marks a customer without a favourite.
- ``_decodificar`` implements "Decodificar" (Figure 6b and 6c), running
  ``construir_alocacao`` with all facilities and the chromosome's order.
  ``_escolher_com_favorita`` uses ``grasp.notas_grasp`` and
  ``BONUS_FAVORITA`` (b = 4).
- For the initial population (Section 7), ``_calcular_preferencias`` builds
  ``Preferencias``. ``_favorita_aleatoria`` and ``_gerar_cromossomo``
  use ``JANELA_INICIAL_FAVORITAS`` (12) and
  ``PROBABILIDADE_LISTA_POR_NOTA`` (75%). The population has
  ``TAMANHO_POPULACAO`` individuals (N = 32).
- Among the operators (Figure 7b and 7c), ``_torneio`` implements "Torneio",
  ``_cruzar`` implements "Cruzar", and ``_mutar`` implements "Mutar".
- For the current phase (Figure 7d), ``_indice_fase`` selects a ``Fase`` from ``FASES``.
- In the genetic algorithm (Figure 7a), ``avaliar_cromossomo`` discards incomplete
  solutions. ``evoluir`` and ``executar_ga`` implement elitism and immigrants.
  ``ESTAGNACAO_PARA_IMIGRANTES`` (25), ``ACRESCIMO_IMIGRANTES`` (8 percentage
  points), and ``TAXA_MAXIMA_IMIGRANTES`` (30%) control the immigrant rate.
  ``Intensificacao`` supplies the hook used by ``ga_pr``.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from itertools import count
from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray

from metaheuristics.trabalho.codigos.construtiva import construir_alocacao
from metaheuristics.trabalho.codigos.grasp import notas_grasp
from metaheuristics.trabalho.codigos.utils import Alocacao
from metaheuristics.trabalho.codigos.utils import FimDaRodada
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import VetorInteiro
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_usadas

SEM_FAVORITA = -1
"""Sentinel −1 for a customer without a favourite facility."""

BONUS_FAVORITA = 4.0
"""Score bonus b = 4 for the customer's favourite facility."""

TAMANHO_POPULACAO = 32
"""Population size N = 32 per generation."""

JANELA_INICIAL_FAVORITAS = 12
"""Favourites of the initial population come from the 12 best options."""

PROBABILIDADE_LISTA_POR_NOTA = 0.75
"""Probability 0.75 of drawing a favourite from the score-ranked list."""

ESTAGNACAO_PARA_IMIGRANTES = 25
"""Number of generations (25) without improvement that raises immigration."""

ACRESCIMO_IMIGRANTES = 0.08
"""Increase of 8 percentage points in the immigrant rate under stagnation."""

TAXA_MAXIMA_IMIGRANTES = 0.30
"""Upper bound of 30% on the immigrant rate under stagnation."""


@dataclass(frozen=True)
class Cromossomo:
    """Encoding of a solution.

    Attributes
    ----------
    ordem : tuple[int, ...]
        Order in which customers are served.
    favoritas : tuple[int, ...]
        Favourite facility of each customer, or ``SEM_FAVORITA``.
    """

    ordem: tuple[int, ...]
    favoritas: tuple[int, ...]


class Individuo(NamedTuple):
    """Chromosome together with the cost of its decoded solution."""

    custo: int
    cromossomo: Cromossomo


Intensificacao = Callable[[list[Individuo], random.Random], list[Individuo]]
"""Optional rule that refines a completed generation using the run's generator."""


@dataclass(frozen=True, eq=False)
class Preferencias:
    """Facilities of each customer sorted from best to worst.

    Only facilities with positive capacity are listed.

    Attributes
    ----------
    por_nota : NDArray[np.int_]
        One row per customer, sorted by transport cost plus fixed cost per
        unit of capacity.
    por_transporte : NDArray[np.int_]
        One row per customer, sorted by transport cost only.
    """

    por_nota: NDArray[np.int_]
    por_transporte: NDArray[np.int_]


@dataclass(frozen=True)
class Fase:
    """Parameters of one phase of the search.

    Attributes
    ----------
    nome : str
        Name of the phase.
    ate_fracao_do_tempo : float
        The phase lasts until this fraction of the time budget.
    tamanho_torneio : int
        Individuals compared in each tournament.
    taxa_imigrantes : float
        Chance that a new individual is a random immigrant.
    probabilidade_mutacao_ordem : float
        Chance of swapping two customers in the order.
    probabilidade_mutacao_favoritas : float
        Chance of drawing new favourites for some customers.
    janela_favoritas : int
        New favourites come from this many best options of the customer.
    maximo_clientes_mutados : int
        Upper bound on the customers that get a new favourite.
    """

    nome: str
    ate_fracao_do_tempo: float
    tamanho_torneio: int
    taxa_imigrantes: float
    probabilidade_mutacao_ordem: float
    probabilidade_mutacao_favoritas: float
    janela_favoritas: int
    maximo_clientes_mutados: int


FASES = (
    Fase("Exploração", 0.35, 2, 0.22, 0.55, 0.85, 12, 12),
    Fase("Transição", 0.75, 3, 0.10, 0.35, 0.70, 8, 6),
    Fase("Intensificação", 1.0, 5, 0.03, 0.20, 0.55, 4, 2),
)
"""Phases of the search, from exploration to intensification."""


# ---------------------------------------------------------------------------
# Decoding (Algorithm 4, "Decodificar"; Figure 6b and 6c)
# ---------------------------------------------------------------------------


def _decodificar(instancia: Instancia, cromossomo: Cromossomo) -> Alocacao | None:
    """Turn a chromosome into an allocation with the greedy construction.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    cromossomo : Cromossomo
        Chromosome to decode.

    Returns
    -------
    Alocacao | None
        The allocation, or None when some customer runs out of eligible
        facilities.
    """
    todas = np.ones(instancia.numero_facilidades, dtype=int)
    escolher = partial(
        _escolher_com_favorita, instancia=instancia, favoritas=cromossomo.favoritas
    )
    return construir_alocacao(instancia, todas, cromossomo.ordem, escolher)


def _escolher_com_favorita(
    cliente: int,
    candidatas: VetorInteiro,
    residual: VetorInteiro,
    *,
    instancia: Instancia,
    favoritas: tuple[int, ...],
) -> int:
    """Pick the facility with the lowest score, or the customer's favourite.

    The score from ``grasp.notas_grasp`` is the transport cost, plus the
    fixed cost per unit of capacity while the facility is unused. The
    favourite wins when it is eligible and its score minus ``BONUS_FAVORITA``
    is below the best score.

    Parameters
    ----------
    cliente : int
        Customer being served.
    candidatas : VetorInteiro
        Eligible facilities.
    residual : VetorInteiro
        Residual capacity of every facility.
    instancia : Instancia
        Problem data.
    favoritas : tuple[int, ...]
        Favourite facility of each customer, or ``SEM_FAVORITA``.

    Returns
    -------
    int
        Chosen facility.
    """
    notas = notas_grasp(instancia, cliente, candidatas, residual)
    posicao_melhor = int(np.argmin(notas))
    favorita = favoritas[cliente]
    if favorita != SEM_FAVORITA:
        posicao_favorita = np.flatnonzero(candidatas == favorita)
        if (
            posicao_favorita.size
            and notas[posicao_favorita[0]] - BONUS_FAVORITA < notas[posicao_melhor]
        ):
            return favorita
    return int(candidatas[posicao_melhor])


# ---------------------------------------------------------------------------
# Initial population (Algorithm 4; Section 7, third paragraph)
# ---------------------------------------------------------------------------


def _calcular_preferencias(instancia: Instancia) -> Preferencias:
    """Sort the facilities of each customer by score and by transport cost.

    Parameters
    ----------
    instancia : Instancia
        Problem data.

    Returns
    -------
    Preferencias
        Sorted facilities of each customer; ties keep the index order.
    """
    ativas = np.flatnonzero(instancia.capacidades > 0)
    custo_por_capacidade = (
        instancia.custos_fixos[ativas] / instancia.capacidades[ativas]
    )
    transporte = instancia.custos_transporte[:, ativas]
    por_nota = ativas[
        np.argsort(transporte + custo_por_capacidade, axis=1, kind="stable")
    ]
    por_transporte = ativas[np.argsort(transporte, axis=1, kind="stable")]
    return Preferencias(por_nota=por_nota, por_transporte=por_transporte)


def _favorita_aleatoria(
    preferencias: Preferencias,
    cliente: int,
    janela: int,
    gerador_aleatorio: random.Random,
) -> int:
    """Draw a favourite among the best options of a customer.

    The options are sorted by score with probability
    ``PROBABILIDADE_LISTA_POR_NOTA`` and by transport cost otherwise.

    Parameters
    ----------
    preferencias : Preferencias
        Sorted facilities of each customer.
    cliente : int
        Customer that gets the favourite.
    janela : int
        The favourite is drawn uniformly among this many first options.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    int
        Favourite facility, or ``SEM_FAVORITA`` when the list is empty.
    """
    if gerador_aleatorio.random() < PROBABILIDADE_LISTA_POR_NOTA:
        opcoes = preferencias.por_nota[cliente]
    else:
        opcoes = preferencias.por_transporte[cliente]
    if opcoes.size == 0:
        return SEM_FAVORITA
    return int(opcoes[gerador_aleatorio.randrange(min(janela, opcoes.size))])


def _gerar_cromossomo(
    instancia: Instancia,
    preferencias: Preferencias,
    ordem_prioritaria: tuple[int, ...],
    tentativa: int,
    janela: int,
    gerador_aleatorio: random.Random,
) -> Cromossomo:
    """Create a chromosome for the initial population or an immigrant.

    Attempt zero serves customers with more conflicts and larger demand first
    and has no favourites. Every third attempt sorts by number of conflicts
    with random ties; the others use a random order. Favourites are drawn for
    every customer except in attempt zero.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    preferencias : Preferencias
        Sorted facilities of each customer.
    ordem_prioritaria : tuple[int, ...]
        Order by number of conflicts and demand, both decreasing.
    tentativa : int
        Number of the attempt.
    janela : int
        Width of the window used to draw favourites.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Cromossomo
        The new chromosome.
    """
    numero_clientes = instancia.numero_clientes
    if tentativa == 0:
        return Cromossomo(ordem_prioritaria, (SEM_FAVORITA,) * numero_clientes)
    if tentativa % 3 == 0:
        ordem = sorted(
            range(numero_clientes),
            key=lambda cliente: (
                -len(instancia.conflitos[cliente]),
                gerador_aleatorio.random(),
            ),
        )
    else:
        ordem = list(range(numero_clientes))
        gerador_aleatorio.shuffle(ordem)
    favoritas = tuple(
        _favorita_aleatoria(preferencias, cliente, janela, gerador_aleatorio)
        for cliente in range(numero_clientes)
    )
    return Cromossomo(tuple(ordem), favoritas)


# ---------------------------------------------------------------------------
# Operators (Figure 7b and 7c)
# ---------------------------------------------------------------------------


def _torneio(
    populacao: list[Individuo], tamanho: int, gerador_aleatorio: random.Random
) -> Cromossomo:
    """Select the cheapest of a few individuals drawn without replacement.

    Parameters
    ----------
    populacao : list[Individuo]
        Current population.
    tamanho : int
        Number of individuals drawn.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Cromossomo
        Chromosome of the winner.
    """
    participantes = gerador_aleatorio.sample(populacao, tamanho)
    return min(participantes, key=lambda individuo: individuo.custo).cromossomo


def _cruzar(
    pai: Cromossomo, mae: Cromossomo, gerador_aleatorio: random.Random
) -> Cromossomo:
    """Combine two parents.

    The order keeps a prefix of the father, cut at a random point, followed
    by the other customers in the order of the mother. Each favourite comes
    from the father or from the mother with equal chance.

    Parameters
    ----------
    pai : Cromossomo
        First parent.
    mae : Cromossomo
        Second parent.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Cromossomo
        The child.
    """
    if len(pai.ordem) == 1:
        return gerador_aleatorio.choice((pai, mae))
    corte = gerador_aleatorio.randrange(1, len(pai.ordem))
    prefixo = pai.ordem[:corte]
    clientes_no_prefixo = set(prefixo)
    restante = tuple(
        cliente for cliente in mae.ordem if cliente not in clientes_no_prefixo
    )
    bits_sorteados = gerador_aleatorio.getrandbits(len(pai.favoritas))
    favoritas = tuple(
        do_pai if bits_sorteados >> posicao & 1 else da_mae
        for posicao, (do_pai, da_mae) in enumerate(zip(pai.favoritas, mae.favoritas))
    )
    return Cromossomo(prefixo + restante, favoritas)


def _mutar(
    cromossomo: Cromossomo,
    preferencias: Preferencias,
    fase: Fase,
    geracoes_sem_melhora: int,
    gerador_aleatorio: random.Random,
) -> Cromossomo:
    """Swap two customers in the order and redraw some favourites.

    Each part mutates with the probability of the current phase. The number
    of customers that get a new favourite grows with the instance size and
    with stagnation, up to the bound of the phase.

    Parameters
    ----------
    cromossomo : Cromossomo
        Chromosome to mutate.
    preferencias : Preferencias
        Sorted facilities of each customer.
    fase : Fase
        Current phase.
    geracoes_sem_melhora : int
        Generations since the best cost last improved.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Cromossomo
        The mutated chromosome.
    """
    numero_clientes = len(cromossomo.ordem)
    ordem, favoritas = cromossomo.ordem, cromossomo.favoritas
    if (
        numero_clientes > 1
        and gerador_aleatorio.random() < fase.probabilidade_mutacao_ordem
    ):
        primeira_posicao, segunda_posicao = gerador_aleatorio.sample(
            range(numero_clientes), 2
        )
        nova_ordem = list(ordem)
        nova_ordem[primeira_posicao], nova_ordem[segunda_posicao] = (
            nova_ordem[segunda_posicao],
            nova_ordem[primeira_posicao],
        )
        ordem = tuple(nova_ordem)
    if gerador_aleatorio.random() < fase.probabilidade_mutacao_favoritas:
        quantidade = min(
            numero_clientes,
            fase.maximo_clientes_mutados,
            max(1, numero_clientes // 125) + geracoes_sem_melhora // 20,
        )
        novas_favoritas = list(favoritas)
        for cliente in gerador_aleatorio.sample(range(numero_clientes), quantidade):
            novas_favoritas[cliente] = _favorita_aleatoria(
                preferencias, cliente, fase.janela_favoritas, gerador_aleatorio
            )
        favoritas = tuple(novas_favoritas)
    return Cromossomo(ordem, favoritas)


# ---------------------------------------------------------------------------
# Phases (Algorithm 4; Figure 7d)
# ---------------------------------------------------------------------------


def _indice_fase(fracao_consumida: float) -> int:
    """Phase that corresponds to the fraction of time already used.

    Parameters
    ----------
    fracao_consumida : float
        Fraction of the time budget already used.

    Returns
    -------
    int
        Index of the phase in ``FASES``.
    """
    for indice, fase in enumerate(FASES[:-1]):
        if fracao_consumida < fase.ate_fracao_do_tempo:
            return indice
    return len(FASES) - 1


# ---------------------------------------------------------------------------
# Genetic algorithm (Algorithm 4; Figure 7a)
# ---------------------------------------------------------------------------


def avaliar_cromossomo(
    instancia: Instancia,
    cromossomo: Cromossomo,
    registro: RegistroRodada,
    *,
    inicial: bool = False,
) -> int | None:
    """Decode a chromosome and record the cost of its solution.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    cromossomo : Cromossomo
        Chromosome to evaluate.
    registro : RegistroRodada
        Run record.
    inicial : bool, optional
        Whether the chromosome belongs to the initial population. Default is
        False.

    Returns
    -------
    int | None
        Cost of the decoded solution, or None when decoding fails.

    Raises
    ------
    FimDaRodada
        When the time budget is over.
    """
    alocacao = _decodificar(instancia, cromossomo)
    if alocacao is None:
        registro.verificar_tempo_limite()
        return None
    abertas = facilidades_usadas(alocacao)
    return registro.avaliar(instancia, alocacao, abertas, inicial=inicial)


def evoluir(
    instancia: Instancia,
    semente: int,
    registro: RegistroRodada,
    intensificar: Intensificacao | None = None,
) -> None:
    """Build the initial population and evolve it until the run stops.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    semente : int
        Seed of the random number generator.
    registro : RegistroRodada
        Run record, which keeps the best solution and stops the loop at the
        deadline.
    intensificar : Intensificacao | None, optional
        Rule that receives each completed generation and the random number
        generator, and returns the population for the next generation.

    Raises
    ------
    FimDaRodada
        When the time budget is over.
    """
    gerador_aleatorio = random.Random(semente)
    preferencias = _calcular_preferencias(instancia)
    ordem_prioritaria = tuple(
        sorted(
            range(instancia.numero_clientes),
            key=lambda cliente: (
                -len(instancia.conflitos[cliente]),
                -instancia.demandas[cliente],
                cliente,
            ),
        )
    )

    populacao: list[Individuo] = []
    for tentativa in count():
        cromossomo = _gerar_cromossomo(
            instancia,
            preferencias,
            ordem_prioritaria,
            tentativa,
            JANELA_INICIAL_FAVORITAS,
            gerador_aleatorio,
        )
        custo = avaliar_cromossomo(instancia, cromossomo, registro, inicial=True)
        if custo is not None:
            populacao.append(Individuo(custo, cromossomo))
            if len(populacao) == TAMANHO_POPULACAO:
                break

    geracoes_sem_melhora = 0
    while True:
        fracao_consumida = registro.fracao_consumida()
        if fracao_consumida >= 1:
            raise FimDaRodada
        indice_fase = _indice_fase(fracao_consumida)
        fase = FASES[indice_fase]
        melhor_custo_anterior = registro.melhor_custo

        taxa_imigrantes = fase.taxa_imigrantes
        ultima_fase = indice_fase == len(FASES) - 1
        if not ultima_fase and geracoes_sem_melhora >= ESTAGNACAO_PARA_IMIGRANTES:
            taxa_imigrantes = min(
                TAXA_MAXIMA_IMIGRANTES, taxa_imigrantes + ACRESCIMO_IMIGRANTES
            )

        nova_populacao = [min(populacao, key=lambda individuo: individuo.custo)]
        while len(nova_populacao) < TAMANHO_POPULACAO:
            if gerador_aleatorio.random() < taxa_imigrantes:
                filho = _gerar_cromossomo(
                    instancia,
                    preferencias,
                    ordem_prioritaria,
                    gerador_aleatorio.randrange(1, 4),
                    fase.janela_favoritas,
                    gerador_aleatorio,
                )
            else:
                pai = _torneio(populacao, fase.tamanho_torneio, gerador_aleatorio)
                mae = _torneio(populacao, fase.tamanho_torneio, gerador_aleatorio)
                filho = _cruzar(pai, mae, gerador_aleatorio)
                filho = _mutar(
                    filho,
                    preferencias,
                    fase,
                    geracoes_sem_melhora,
                    gerador_aleatorio,
                )
            custo = avaliar_cromossomo(instancia, filho, registro)
            if custo is not None:
                nova_populacao.append(Individuo(custo, filho))
        populacao = nova_populacao
        if intensificar is not None:
            populacao = intensificar(populacao, gerador_aleatorio)

        if registro.melhor_custo == melhor_custo_anterior:
            geracoes_sem_melhora += 1
        else:
            geracoes_sem_melhora = 0


def executar_ga(
    instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run the genetic algorithm until the time limit.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    semente : int
        Seed of the random number generator.
    limite_segundos : float
        Time budget, in seconds.

    Returns
    -------
    ResultadoRodada
        Best solution found and statistics of the run. The initial cost is
        the best cost of the initial population.
    """
    return executar_rodada(evoluir, instancia, semente, limite_segundos)

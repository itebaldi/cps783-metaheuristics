"""Genetic algorithm with mixed path relinking on chromosomes.

Final article: Section 7.2, "Path-relinking aplicado ao Algoritmo Genético",
Algorithm 3 (Appendix A).

At regular intervals, the best individual is relinked with a guide from
the elite pool, which considers the three best distinct chromosomes in each
generation. Moves copy favourite facilities or swap customer positions.
The usual greedy decoder evaluates the intermediate chromosomes. A distinct
result can enter the population if it improves on the worst individual.

Correspondence with the article
-------------------------------
- ``diferencas_cromossomos`` and ``distancia_cromossomos`` compare the
  favourites (ϕ) and customer order (π). ``aplicar_movimento`` copies a
  favourite or swaps two customers to match a position in the guide.
- ``_Reconexao`` offers up to ``CANDIDATOS_ELITE`` (3) distinct individuals
  per generation and relinks every ``INTERVALO_RECONEXAO`` (20) generations.
  It uses ``ga.avaliar_cromossomo`` to evaluate intermediate chromosomes.
- ``_buscar`` passes the intensification hook to ``ga.evoluir``.
  ``executar_ga_pr`` runs the genetic algorithm with this hook.
"""

import random
from functools import partial

from metaheuristics.trabalho.codigos.ga import Cromossomo
from metaheuristics.trabalho.codigos.ga import Individuo
from metaheuristics.trabalho.codigos.ga import avaliar_cromossomo
from metaheuristics.trabalho.codigos.ga import evoluir
from metaheuristics.trabalho.codigos.path_relinking import SolucaoElite
from metaheuristics.trabalho.codigos.path_relinking import atualizar_elite
from metaheuristics.trabalho.codigos.path_relinking import reconectar
from metaheuristics.trabalho.codigos.path_relinking import sortear_guia
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import executar_rodada

TAMANHO_ELITE = 10
"""Maximum number of chromosomes in the elite pool."""

DIFERENCA_MINIMA = 2
"""Minimum distance for a candidate that does not beat the best elite cost."""

INTERVALO_RECONEXAO = 20
"""Number of generations between relinking attempts."""

CANDIDATOS_ELITE = 3
"""Maximum number of distinct chromosomes offered to the pool per generation."""

PASSOS_RECONEXAO = 20
"""Maximum steps in each path relinking call."""

AMOSTRA_RECONEXAO = 8
"""Maximum moves sampled at each relinking step."""

MovimentoCromossomo = tuple[str, int]
"""A favourite by customer index, or a position in the customer order."""


# ---------------------------------------------------------------------------
# Chromosome representation and moves (Section 7.2)
# ---------------------------------------------------------------------------


def diferencas_cromossomos(
    primeiro: Cromossomo, segundo: Cromossomo
) -> list[MovimentoCromossomo]:
    """List the differing favourite facilities and customer positions.

    Parameters
    ----------
    primeiro : Cromossomo
        First chromosome.
    segundo : Cromossomo
        Second chromosome of the same instance.

    Returns
    -------
    list of MovimentoCromossomo
        One move for each differing attribute.
    """
    favoritas = [
        ("favorita", cliente)
        for cliente, (favorita_no_primeiro, favorita_no_segundo) in enumerate(
            zip(primeiro.favoritas, segundo.favoritas)
        )
        if favorita_no_primeiro != favorita_no_segundo
    ]
    posicoes = [
        ("posicao", posicao)
        for posicao, (cliente_no_primeiro, cliente_no_segundo) in enumerate(
            zip(primeiro.ordem, segundo.ordem)
        )
        if cliente_no_primeiro != cliente_no_segundo
    ]
    return favoritas + posicoes


def aplicar_movimento(
    corrente: Cromossomo, alvo: Cromossomo, movimento: MovimentoCromossomo
) -> Cromossomo:
    """Copy a target favourite or place a customer in its target position.

    A position move swaps two customers so the order remains a permutation.

    Parameters
    ----------
    corrente, alvo : Cromossomo
        Chromosomes at the moving and target ends of the path.
    movimento : MovimentoCromossomo
        Attribute to bring from the target.

    Returns
    -------
    Cromossomo
        Chromosome after applying the move.
    """
    tipo, indice = movimento
    if tipo == "favorita":
        favoritas = list(corrente.favoritas)
        favoritas[indice] = alvo.favoritas[indice]
        return Cromossomo(corrente.ordem, tuple(favoritas))

    ordem = list(corrente.ordem)
    outra = ordem.index(alvo.ordem[indice])
    ordem[indice], ordem[outra] = ordem[outra], ordem[indice]
    return Cromossomo(tuple(ordem), corrente.favoritas)


def distancia_cromossomos(primeiro: Cromossomo, segundo: Cromossomo) -> int:
    """Count the differing favourite facilities and customer positions.

    Parameters
    ----------
    primeiro : Cromossomo
        First chromosome.
    segundo : Cromossomo
        Second chromosome of the same instance.

    Returns
    -------
    int
        Number of differing attributes.
    """
    return len(diferencas_cromossomos(primeiro, segundo))


# ---------------------------------------------------------------------------
# Generation intensification (Section 7.2, Algorithm 3)
# ---------------------------------------------------------------------------


class _Reconexao:
    """Track elite chromosomes and relink every few generations.

    Parameters
    ----------
    instancia : Instancia
        Problem data used by the decoder.
    registro : RegistroRodada
        Run record shared with the genetic algorithm.
    """

    def __init__(self, instancia: Instancia, registro: RegistroRodada) -> None:
        """Initialise the elite pool and generation counter."""
        self.instancia = instancia
        self.registro = registro
        self.elite: list[SolucaoElite[Cromossomo]] = []
        self.geracao = 0

    def __call__(
        self, populacao: list[Individuo], gerador_aleatorio: random.Random
    ) -> list[Individuo]:
        """Update the pool and offer a relinked chromosome to the population."""
        self.geracao += 1
        por_custo = sorted(populacao, key=lambda individuo: individuo.custo)
        vistos: set[Cromossomo] = set()
        for individuo in por_custo:
            if individuo.cromossomo in vistos:
                continue
            vistos.add(individuo.cromossomo)
            atualizar_elite(
                self.elite,
                SolucaoElite(individuo.cromossomo, individuo.custo),
                distancia_cromossomos,
                TAMANHO_ELITE,
                DIFERENCA_MINIMA,
            )
            if len(vistos) == CANDIDATOS_ELITE:
                break
        if self.geracao % INTERVALO_RECONEXAO:
            return populacao

        melhor = por_custo[0]
        ponta = SolucaoElite(melhor.cromossomo, melhor.custo)
        guia = sortear_guia(
            self.elite, ponta.estado, distancia_cromossomos, gerador_aleatorio
        )
        if guia is None:
            return populacao

        avaliar = partial(avaliar_cromossomo, self.instancia, registro=self.registro)
        religada = reconectar(
            ponta,
            guia,
            diferencas_cromossomos,
            aplicar_movimento,
            avaliar,
            PASSOS_RECONEXAO,
            AMOSTRA_RECONEXAO,
            gerador_aleatorio,
        )
        if religada is None:
            return populacao

        atualizar_elite(
            self.elite,
            religada,
            distancia_cromossomos,
            TAMANHO_ELITE,
            DIFERENCA_MINIMA,
        )
        pior = max(range(len(populacao)), key=lambda indice: populacao[indice].custo)
        if religada.custo < populacao[pior].custo and all(
            individuo.cromossomo != religada.estado for individuo in populacao
        ):
            populacao = list(populacao)
            populacao[pior] = Individuo(religada.custo, religada.estado)
        return populacao


def _buscar(instancia: Instancia, semente: int, registro: RegistroRodada) -> None:
    """Run the genetic algorithm with its path relinking hook."""
    evoluir(
        instancia, semente, registro, intensificar=_Reconexao(instancia, registro)
    )


def executar_ga_pr(
    instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run the genetic algorithm with path relinking until the time limit.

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
        Best solution found and statistics of the run.
    """
    return executar_rodada(_buscar, instancia, semente, limite_segundos)

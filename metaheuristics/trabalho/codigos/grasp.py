"""GRASP and GRASP with simulated annealing on the allocation matrix.

Article: Section 6.1 (subsec:grasp_sa), "GRASP e GRASP com Simulated
Annealing", Algorithm 2 (alg:grasp-sa) and Figure 2 (fig:grasp-sa).

Each restart builds an allocation from a restricted candidate list,
alternating between the facilities opened by the fixed-cost-to-capacity
rule and all facilities. The local search proposes transfers, swaps,
closures or replacements. GRASP accepts improvements. GRASP with simulated
annealing applies the Metropolis criterion with an initial temperature
proportional to the starting cost.

Correspondence with the article
-------------------------------
- In "ConstruirComRCL" (Algorithm 2, Figure 2a), ``notas_grasp`` adds
  f_j/C_j to c_ij while the facility is unused. ``_escolher_da_lista_restrita`` uses
  min + α(max − min) with ``ALPHA_CONSTRUCAO``.
  ``construir_solucao_grasp`` runs ``construir_alocacao`` with a shuffled
  order.
- The "movimento de vizinhança" of Algorithm 2 (Figure 2b) comes from the
  functions below. ``_propor_transferencia_ou_troca`` tries transfers or
  swaps up to ``MAXIMO_TENTATIVAS_TRANSFERENCIA`` times.
- ``fechar_ou_trocar`` closes or replaces a facility (Figure 2b) through
  ``_escolher_reposicao`` and the "reparo guloso" in
  ``_reparar_fechamento``, returning a ``Reparo``. The move uses
  ``PROBABILIDADE_FECHAMENTO`` (0.25), ``AMOSTRA_ORIGENS`` (4) and
  ``AMOSTRA_DESTINOS`` (8).
- For a local search step, ``_vizinho_matricial`` tries a closure or replacement
  first with probability 0.25 and otherwise tries a transfer or swap first.
  ``PASSOS_BUSCA_LOCAL`` limits each search to 120 steps.
- In "Aceita" and the cooling (Algorithm 2, Figure 2c),
  ``FATOR_TEMPERATURA_INICIAL`` sets τ (5% of the initial cost),
  ``FATOR_RESFRIAMENTO`` sets β (0.97), and ``TEMPERATURA_MINIMA`` ends
  cooling. ``aceita_metropolis`` uses e^(−Δ/T).
- ``_buscar`` implements Algorithm 2, and ``usar_sa`` picks the branch of
  "Aceita" ("se for o GRASP" or GRASP + SA). Entry points are ``executar_grasp`` and
  ``executar_grasp_sa``.
"""

import math
import random
from collections.abc import Iterable
from dataclasses import dataclass
from functools import partial
from itertools import count

import numpy as np
from numpy.typing import NDArray

from metaheuristics.trabalho.codigos.construtiva import construir_alocacao
from metaheuristics.trabalho.codigos.construtiva import facilidades_abertas_por_razao
from metaheuristics.trabalho.codigos.utils import Alocacao
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import VetorInteiro
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_usadas

ALPHA_CONSTRUCAO = 0.05
"""Width α = 0.05 of the restricted candidate list (Section 6.1)."""

MAXIMO_TENTATIVAS_TRANSFERENCIA = 30
"""Up to 30 attempts to find a feasible transfer or swap."""

PROBABILIDADE_FECHAMENTO = 0.25
"""Probability 0.25 of a closure or replacement before other moves."""

AMOSTRA_ORIGENS = 4
"""Sample of 4 open facilities when choosing one to close."""

AMOSTRA_DESTINOS = 8
"""Sample of 8 closed facilities when choosing a replacement."""

PASSOS_BUSCA_LOCAL = 120
"""Maximum of 120 neighbours drawn per restart (Algorithm 2)."""

FATOR_TEMPERATURA_INICIAL = 0.05
"""Initial temperature factor τ = 0.05 of the starting cost."""

FATOR_RESFRIAMENTO = 0.97
"""Cooling factor β = 0.97 after each evaluated neighbour."""

TEMPERATURA_MINIMA = 1e-12
"""Temperature threshold of 1e-12 for stopping the annealing."""


@dataclass(eq=False)
class Reparo:
    """Solution obtained after closing, and possibly replacing, a facility.

    Attributes
    ----------
    alocacao : Alocacao
        Repaired allocation.
    abertas : VetorInteiro
        Binary vector of open facilities after the move.
    fechada : int
        Facility that was closed.
    destinos_afetados : set[int]
        Facilities that received the load of the closed one.
    """

    alocacao: Alocacao
    abertas: VetorInteiro
    fechada: int
    destinos_afetados: set[int]


# ---------------------------------------------------------------------------
# Restricted candidate list (Algorithm 2, "ConstruirComRCL"; Figure 2a)
# ---------------------------------------------------------------------------


def notas_grasp(
    instancia: Instancia,
    cliente: int,
    candidatas: VetorInteiro,
    residual: VetorInteiro,
) -> NDArray[np.float64]:
    """Score each candidate in the GRASP restricted candidate list.

    The score is the transport cost to the customer plus, while the
    facility is still unused, its fixed cost divided by its capacity.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    cliente : int
        Customer being served.
    candidatas : VetorInteiro
        Eligible facilities.
    residual : VetorInteiro
        Residual capacity of every facility.

    Returns
    -------
    NDArray[np.float64]
        Scores in the same order as the candidate facilities.
    """
    capacidades = instancia.capacidades[candidatas]
    primeiro_uso = residual[candidatas] == capacidades
    return (
        instancia.custos_transporte[cliente, candidatas]
        + instancia.custos_fixos[candidatas] * primeiro_uso / capacidades
    )


def _escolher_da_lista_restrita(
    cliente: int,
    candidatas: VetorInteiro,
    residual: VetorInteiro,
    *,
    instancia: Instancia,
    alpha: float,
    gerador_aleatorio: random.Random,
) -> int:
    """GRASP rule: draw a facility from the restricted candidate list (RCL).

    The score of a candidate is its transport cost to the customer. A
    facility still unused also pays its fixed cost divided by its capacity.
    The RCL keeps the candidates whose score is within ``alpha`` of the range
    between the best and the worst score.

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
    alpha : float
        Width of the list, from 0 (greedy) to 1 (random).
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    int
        Facility drawn uniformly from the RCL.
    """
    notas = notas_grasp(instancia, cliente, candidatas, residual)
    menor_nota, maior_nota = notas.min(), notas.max()
    lista_restrita = candidatas[
        notas <= menor_nota + alpha * (maior_nota - menor_nota)
    ]
    return int(gerador_aleatorio.choice(lista_restrita.tolist()))


def construir_solucao_grasp(
    instancia: Instancia,
    disponiveis: VetorInteiro,
    clientes: Iterable[int],
    gerador_aleatorio: random.Random,
) -> Alocacao | None:
    """GRASP construction: shuffle the customers and build with the RCL.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    disponiveis : VetorInteiro
        Binary vector of the facilities that may be used.
    clientes : Iterable[int]
        Customers to serve, in any order.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Alocacao | None
        The allocation, or None when the construction gets stuck.
    """
    ordem_clientes = list(clientes)
    gerador_aleatorio.shuffle(ordem_clientes)
    escolher = partial(
        _escolher_da_lista_restrita,
        instancia=instancia,
        alpha=ALPHA_CONSTRUCAO,
        gerador_aleatorio=gerador_aleatorio,
    )
    return construir_alocacao(instancia, disponiveis, ordem_clientes, escolher)


# ---------------------------------------------------------------------------
# Transfer and swap (Algorithm 2, "movimento de vizinhança"; Figure 2b)
# ---------------------------------------------------------------------------


def _propor_transferencia_ou_troca(
    instancia: Instancia, alocacao: Alocacao, gerador_aleatorio: random.Random
) -> tuple[Alocacao, VetorInteiro] | None:
    """Move part of a shipment to another facility, or swap two shipments.

    A shipment (customer, origin) and a destination are drawn. With
    probability 1/2, part of the shipment goes to the destination, within its
    free capacity. Otherwise, another customer of the destination sends the
    same quantity the other way. Moves that put conflicting customers together
    are discarded and the draw is repeated.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    alocacao : Alocacao
        Current allocation.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    tuple[Alocacao, VetorInteiro] | None
        New allocation and its open facilities, or None after too many
        rejected draws.
    """
    if instancia.numero_facilidades < 2:
        return None
    envios = [
        (int(cliente), int(facilidade))
        for cliente, facilidade in np.argwhere(alocacao > 0)
    ]
    if not envios:
        return None

    cargas = alocacao.sum(axis=0)
    for _tentativa in range(MAXIMO_TENTATIVAS_TRANSFERENCIA):
        cliente, origem = gerador_aleatorio.choice(envios)
        destino = gerador_aleatorio.randrange(instancia.numero_facilidades - 1)
        if destino >= origem:
            destino += 1

        nova_alocacao = alocacao.copy()
        eh_troca = gerador_aleatorio.random() >= 0.5
        outro_cliente = -1
        if eh_troca:
            outros_clientes = [
                atendido
                for atendido in np.flatnonzero(alocacao[:, destino]).tolist()
                if atendido != cliente
            ]
            if not outros_clientes:
                continue
            outro_cliente = gerador_aleatorio.choice(outros_clientes)
            limite = min(
                int(alocacao[cliente, origem]), int(alocacao[outro_cliente, destino])
            )
            quantidade = gerador_aleatorio.randint(1, limite)
            nova_alocacao[outro_cliente, destino] -= quantidade
            nova_alocacao[outro_cliente, origem] += quantidade
        else:
            capacidade_livre = int(instancia.capacidades[destino] - cargas[destino])
            limite = min(int(alocacao[cliente, origem]), capacidade_livre)
            if limite <= 0:
                continue
            quantidade = gerador_aleatorio.randint(1, limite)

        nova_alocacao[cliente, origem] -= quantidade
        nova_alocacao[cliente, destino] += quantidade
        if np.any(nova_alocacao[instancia.indices_conflitos[cliente], destino]):
            continue
        if eh_troca and np.any(
            nova_alocacao[instancia.indices_conflitos[outro_cliente], origem]
        ):
            continue
        return nova_alocacao, facilidades_usadas(nova_alocacao)
    return None


# ---------------------------------------------------------------------------
# Close or replace a facility (Algorithm 2, "movimento de vizinhança"; Figure 2b)
# ---------------------------------------------------------------------------


def fechar_ou_trocar(
    instancia: Instancia,
    alocacao: Alocacao,
    abertas: VetorInteiro,
    gerador_aleatorio: random.Random,
) -> Reparo | None:
    """Propose closing an open facility, or replacing it by a closed one.

    A few open facilities are sampled and the one with the highest fixed cost
    per unit of load is chosen. If the other open facilities still cover the
    demand, closing it is tried with probability 1/2 (always if it carries no
    load). Otherwise, or if closing fails, a closed facility is chosen to
    replace it. Closing is tried last if the replacement also fails.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    alocacao : Alocacao
        Current allocation.
    abertas : VetorInteiro
        Binary vector of open facilities.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Reparo | None
        The repaired solution, or None when no move is feasible.
    """
    ativas = np.flatnonzero(abertas).tolist()
    if not ativas:
        return None
    cargas = alocacao.sum(axis=0)
    amostra = gerador_aleatorio.sample(ativas, min(AMOSTRA_ORIGENS, len(ativas)))
    origem = max(
        amostra,
        key=lambda facilidade: (
            instancia.custos_fixos[facilidade] / max(1, int(cargas[facilidade]))
        ),
    )
    demanda_total = int(instancia.demandas.sum())
    capacidade_restante = int(instancia.capacidades @ abertas) - int(
        instancia.capacidades[origem]
    )

    pode_fechar = capacidade_restante >= demanda_total
    if pode_fechar and (cargas[origem] == 0 or gerador_aleatorio.random() < 0.5):
        reparo = _reparar_fechamento(instancia, alocacao, abertas, cargas, origem)
        if reparo is not None:
            return reparo
        pode_fechar = False
    reposicao = _escolher_reposicao(
        instancia, alocacao, abertas, origem, capacidade_restante, gerador_aleatorio
    )
    if reposicao is not None:
        reparo = _reparar_fechamento(
            instancia, alocacao, abertas, cargas, origem, reposicao
        )
        if reparo is not None:
            return reparo
    if pode_fechar:
        return _reparar_fechamento(instancia, alocacao, abertas, cargas, origem)
    return None


def _escolher_reposicao(
    instancia: Instancia,
    alocacao: Alocacao,
    abertas: VetorInteiro,
    origem: int,
    capacidade_restante: int,
    gerador_aleatorio: random.Random,
) -> int | None:
    """Pick a closed facility to take over the load of the one being closed.

    Only closed facilities that, added to the remaining open capacity, cover
    the demand are considered. Among a sample of them, the one with the lowest
    average transport cost for the customers of the origin, plus fixed cost
    per unit of capacity, is chosen.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    alocacao : Alocacao
        Current allocation.
    abertas : VetorInteiro
        Binary vector of open facilities.
    origem : int
        Facility being closed.
    capacidade_restante : int
        Open capacity without the origin.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    int | None
        The replacement, or None when no closed facility qualifies.
    """
    fechadas = np.flatnonzero(
        (abertas == 0)
        & (instancia.capacidades > 0)
        & (capacidade_restante + instancia.capacidades >= instancia.demandas.sum())
    ).tolist()
    if not fechadas:
        return None
    candidatas = gerador_aleatorio.sample(
        fechadas, min(AMOSTRA_DESTINOS, len(fechadas))
    )
    clientes = np.flatnonzero(alocacao[:, origem])
    quantidades = alocacao[clientes, origem]
    custo_transporte = (
        quantidades @ instancia.custos_transporte[np.ix_(clientes, candidatas)]
    )
    notas = custo_transporte / max(1, int(quantidades.sum())) + (
        instancia.custos_fixos[candidatas] / instancia.capacidades[candidatas]
    )
    return candidatas[int(notas.argmin())]


def _reparar_fechamento(
    instancia: Instancia,
    alocacao: Alocacao,
    abertas: VetorInteiro,
    cargas: VetorInteiro,
    origem: int,
    reposicao: int | None = None,
) -> Reparo | None:
    """Close a facility and reassign only the shipments that left it.

    The customers of the closed facility are served again, those with more
    conflicts and larger quantities first. Each one goes to the cheapest
    allowed facilities, where allowed means open, with residual capacity and
    serving no customer in conflict with it. A replacement facility, while
    still unused, also pays its fixed cost per unit of capacity.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    alocacao : Alocacao
        Current allocation.
    abertas : VetorInteiro
        Binary vector of open facilities.
    cargas : VetorInteiro
        Load of each facility in the current allocation.
    origem : int
        Facility to close.
    reposicao : int | None, optional
        Closed facility opened in its place. Default is None, a pure closing.

    Returns
    -------
    Reparo | None
        The repaired solution, or None when the load does not fit.
    """
    novas_abertas = abertas.copy()
    novas_abertas[origem] = 0
    carga_removida = int(cargas[origem])
    if carga_removida == 0:
        return Reparo(alocacao, novas_abertas, origem, set())
    penalidades = np.zeros(instancia.numero_facilidades)
    if reposicao is not None:
        novas_abertas[reposicao] = 1
        penalidades[reposicao] = (
            instancia.custos_fixos[reposicao] / instancia.capacidades[reposicao]
        )

    residual = (instancia.capacidades - cargas) * novas_abertas
    if int(residual.sum()) < carga_removida:
        return None

    clientes = sorted(
        np.flatnonzero(alocacao[:, origem]).tolist(),
        key=lambda cliente: (
            -len(instancia.indices_conflitos[cliente]),
            -alocacao[cliente, origem],
            cliente,
        ),
    )
    nova_alocacao = alocacao.copy()
    nova_alocacao[:, origem] = 0
    destinos_afetados: set[int] = set()
    for cliente in clientes:
        quantidade_restante = int(alocacao[cliente, origem])
        destinos = np.flatnonzero(residual)
        conflitos = instancia.indices_conflitos[cliente]
        if conflitos.size and destinos.size:
            sem_conflito = ~np.any(
                nova_alocacao[np.ix_(conflitos, destinos)] > 0, axis=0
            )
            destinos = destinos[sem_conflito]
        if int(residual[destinos].sum()) < quantidade_restante:
            return None

        custos = (
            instancia.custos_transporte[cliente, destinos] + penalidades[destinos]
        )
        for destino in destinos[np.lexsort((-residual[destinos], custos))]:
            quantidade = min(quantidade_restante, int(residual[destino]))
            nova_alocacao[cliente, destino] += quantidade
            residual[destino] -= quantidade
            quantidade_restante -= quantidade
            destinos_afetados.add(int(destino))
            penalidades[destino] = 0
            if quantidade_restante == 0:
                break

    if reposicao is not None and reposicao not in destinos_afetados:
        novas_abertas[reposicao] = 0
    return Reparo(nova_alocacao, novas_abertas, origem, destinos_afetados)


# ---------------------------------------------------------------------------
# Neighbour of a local search step (Algorithm 2)
# ---------------------------------------------------------------------------


def _vizinho_matricial(
    instancia: Instancia,
    alocacao: Alocacao,
    abertas: VetorInteiro,
    gerador_aleatorio: random.Random,
) -> tuple[Alocacao, VetorInteiro] | None:
    """Draw a neighbour of the matrix GRASP.

    With probability ``PROBABILIDADE_FECHAMENTO``, closing or replacing a
    facility is tried first. Otherwise, or if it fails, a transfer or swap is
    tried. Closing or replacing is the last resort when it was not tried yet.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    alocacao : Alocacao
        Current allocation.
    abertas : VetorInteiro
        Binary vector of open facilities.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    tuple[Alocacao, VetorInteiro] | None
        Feasible neighbour and its open facilities, or None if no move works.
    """
    tentou_fechamento = gerador_aleatorio.random() < PROBABILIDADE_FECHAMENTO
    if tentou_fechamento:
        reparo = fechar_ou_trocar(instancia, alocacao, abertas, gerador_aleatorio)
        if reparo is not None:
            return reparo.alocacao, reparo.abertas

    vizinho = _propor_transferencia_ou_troca(instancia, alocacao, gerador_aleatorio)
    if vizinho is not None:
        return vizinho
    if not tentou_fechamento:
        reparo = fechar_ou_trocar(instancia, alocacao, abertas, gerador_aleatorio)
        if reparo is not None:
            return reparo.alocacao, reparo.abertas
    return None


# ---------------------------------------------------------------------------
# Acceptance (Algorithm 2, "Aceita"; Figure 2c)
# ---------------------------------------------------------------------------


def aceita_metropolis(
    variacao_custo: float, temperatura: float, gerador_aleatorio: random.Random
) -> bool:
    """Metropolis criterion for a minimisation problem.

    Moves that do not increase the cost are always accepted. A worse move is
    accepted with probability ``exp(-variacao_custo / temperatura)``.

    Parameters
    ----------
    variacao_custo : float
        Cost of the neighbour minus the current cost.
    temperatura : float
        Current temperature, positive.
    gerador_aleatorio : random.Random
        Random number generator, used only for worse moves.

    Returns
    -------
    bool
        Whether the neighbour is accepted.
    """
    if variacao_custo <= 0:
        return True
    return gerador_aleatorio.random() < math.exp(-variacao_custo / temperatura)


# ---------------------------------------------------------------------------
# GRASP and GRASP + SA (Algorithm 2)
# ---------------------------------------------------------------------------


def _buscar(
    instancia: Instancia, semente: int, registro: RegistroRodada, *, usar_sa: bool
) -> None:
    """Alternate GRASP constructions and local searches until the run stops.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    semente : int
        Seed of the random number generator.
    registro : RegistroRodada
        Run record, which keeps the best solution and stops the loop at the
        deadline.
    usar_sa : bool
        Whether to use simulated annealing during the local search.
    """
    gerador_aleatorio = random.Random(semente)
    abertas_pela_razao = facilidades_abertas_por_razao(instancia)
    todas = np.ones(instancia.numero_facilidades, dtype=int)

    for reinicio in count():
        registro.verificar_tempo_limite()
        disponiveis = abertas_pela_razao if reinicio % 2 == 0 else todas
        alocacao = construir_solucao_grasp(
            instancia,
            disponiveis,
            range(instancia.numero_clientes),
            gerador_aleatorio,
        )
        if alocacao is None:
            continue
        abertas = facilidades_usadas(alocacao)
        custo_atual = registro.avaliar(instancia, alocacao, abertas, inicial=True)
        temperatura = FATOR_TEMPERATURA_INICIAL * custo_atual

        for _passo in range(PASSOS_BUSCA_LOCAL):
            if usar_sa and temperatura <= TEMPERATURA_MINIMA:
                break
            vizinho = _vizinho_matricial(
                instancia, alocacao, abertas, gerador_aleatorio
            )
            if vizinho is None:
                break
            alocacao_vizinha, abertas_vizinhas = vizinho
            custo_vizinho = registro.avaliar(
                instancia, alocacao_vizinha, abertas_vizinhas
            )
            variacao_custo = custo_vizinho - custo_atual
            aceita = (
                aceita_metropolis(variacao_custo, temperatura, gerador_aleatorio)
                if usar_sa
                else variacao_custo < 0
            )
            if aceita:
                alocacao, abertas = alocacao_vizinha, abertas_vizinhas
                custo_atual = custo_vizinho
            if usar_sa:
                temperatura *= FATOR_RESFRIAMENTO


def executar_grasp(
    instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run the GRASP until the time limit.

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
    return executar_rodada(
        partial(_buscar, usar_sa=False), instancia, semente, limite_segundos
    )


def executar_grasp_sa(
    instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run the GRASP with simulated annealing until the time limit.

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
    return executar_rodada(
        partial(_buscar, usar_sa=True), instancia, semente, limite_segundos
    )

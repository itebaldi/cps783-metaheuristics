"""Shared construction and multi-start greedy heuristic.

Article: Section 5 (sec:construtiva), "Heurística Construtiva",
Algorithm 1 (alg:gulosa) and Figure 1 (fig:construcao-gulosa-grasp).

The construction serves each customer in order, letting the method choose
among the eligible facilities. The greedy heuristic first uses a priority
order and the smallest transport cost, then varies the order and adds noise
to the choice of facility at each restart.

Correspondence with the article
-------------------------------
- ``construir_alocacao`` implements the loop shared by "ConstruirGulosa"
  (Algorithm 1), "ConstruirComRCL" (Algorithm 2) and "Decodificar"
  (Algorithm 4). It takes an ``EscolhaFacilidade``, the line that picks the
  facility j in each of them.
- ``facilidades_abertas_por_razao`` opens the initial facilities D⁰
  (Algorithm 1) in increasing f_j/C_j order until capacity covers demand.
- In "ConstruirGulosa" (Algorithm 1, Figure 1), ``_escolher_menor_transporte``
  makes the first choice without noise. ``_escolher_com_ruido`` adds noise
  between 0 and ``RUIDO_MAXIMO`` (30).
- In Algorithm 1, ``_buscar`` sets the priority order by
  conflicts and then demand. ``_ordem_aleatoria`` sorts by demand with random
  ties every third restart and otherwise shuffles the customers.
- The multi-start greedy heuristic (Algorithm 1) runs through ``_buscar``
  and ``executar_gulosa``. It uses ``FRACAO_ABERTURA_MINIMA`` for
  "no primeiro terço do tempo".
"""

import math
import random
from collections.abc import Callable
from collections.abc import Iterable
from functools import partial
from itertools import count
from time import perf_counter

import numpy as np

from metaheuristics.trabalho.codigos.utils import Alocacao
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import VetorInteiro
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_usadas

RUIDO_MAXIMO = 30.0
"""Upper bound of 30 on the uniform noise added to the transport cost."""

FRACAO_ABERTURA_MINIMA = 1 / 3
"""First third of the time reserved for the minimum set of open facilities."""


EscolhaFacilidade = Callable[[int, VetorInteiro, VetorInteiro], int]
"""Rule that picks a facility, given the customer, candidates and residuals."""


# ---------------------------------------------------------------------------
# Construction loop shared by every method (Algorithms 1, 2 and 4)
# ---------------------------------------------------------------------------


def construir_alocacao(
    instancia: Instancia,
    disponiveis: VetorInteiro,
    ordem_clientes: Iterable[int],
    escolher_facilidade_fn: EscolhaFacilidade,
) -> Alocacao | None:
    """Serve the customers one by one, in the given order.

    While a customer still has demand, the eligible facilities are those with
    residual capacity that serve no customer in conflict with it. The choice
    rule picks one of them, which sends as much as it can. After each
    shipment, the customers in conflict with the one served are blocked at
    that facility.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    disponiveis : VetorInteiro
        Binary vector of the facilities that may be used.
    ordem_clientes : Iterable[int]
        Order in which customers are served.
    escolher_facilidade : EscolhaFacilidade
        Rule called as ``escolher_facilidade(cliente, candidatas, residual)``
        that returns one of the candidate facilities.

    Returns
    -------
    Alocacao | None
        The allocation, or None when some customer runs out of eligible
        facilities.
    """
    formato = (instancia.numero_clientes, instancia.numero_facilidades)
    alocacao = np.zeros(formato, dtype=int)
    residual = instancia.capacidades * disponiveis
    bloqueadas = np.zeros(formato, dtype=bool)

    for cliente in ordem_clientes:
        demanda_restante = int(instancia.demandas[cliente])
        while demanda_restante > 0:
            candidatas = np.flatnonzero((residual > 0) & ~bloqueadas[cliente])
            if candidatas.size == 0:
                return None
            facilidade = escolher_facilidade_fn(cliente, candidatas, residual)
            quantidade = min(demanda_restante, int(residual[facilidade]))
            alocacao[cliente, facilidade] += quantidade
            residual[facilidade] -= quantidade
            demanda_restante -= quantidade
            bloqueadas[instancia.indices_conflitos[cliente], facilidade] = True
    return alocacao


# ---------------------------------------------------------------------------
# Initial facilities D⁰ (Algorithm 1)
# ---------------------------------------------------------------------------


def facilidades_abertas_por_razao(instancia: Instancia) -> VetorInteiro:
    """Open the cheapest facilities per unit of capacity until demand is covered.

    Facilities are sorted by fixed cost divided by capacity, ties broken by
    index, and opened in that order until the open capacity reaches the total
    demand.

    Parameters
    ----------
    instancia : Instancia
        Problem data.

    Returns
    -------
    VetorInteiro
        Binary vector with the facilities opened by this rule.

    Raises
    ------
    ValueError
        If not even all facilities together cover the demand.
    """
    razoes = [
        custo_fixo / capacidade if capacidade > 0 else math.inf
        for custo_fixo, capacidade in zip(
            instancia.custos_fixos.tolist(), instancia.capacidades.tolist()
        )
    ]
    ordem = sorted(
        range(instancia.numero_facilidades),
        key=lambda facilidade: (razoes[facilidade], facilidade),
    )
    demanda_total = int(instancia.demandas.sum())
    abertas = np.zeros(instancia.numero_facilidades, dtype=int)
    capacidade_aberta = 0
    for facilidade in ordem:
        abertas[facilidade] = 1
        capacidade_aberta += int(instancia.capacidades[facilidade])
        if capacidade_aberta >= demanda_total:
            return abertas
    raise ValueError("A capacidade total é menor que a demanda total.")


# ---------------------------------------------------------------------------
# Choice rule of the greedy heuristic (Algorithm 1, "ConstruirGulosa"; Figure 1)
# ---------------------------------------------------------------------------


def _escolher_menor_transporte(
    cliente: int,
    candidatas: VetorInteiro,
    residual: VetorInteiro,
    *,
    instancia: Instancia,
) -> int:
    """Pick the facility with the lowest transport cost.

    Ties go to the facility with more residual capacity.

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

    Returns
    -------
    int
        Chosen facility.
    """
    ordem = np.lexsort(
        (-residual[candidatas], instancia.custos_transporte[cliente, candidatas])
    )
    return int(candidatas[ordem[0]])


def _escolher_com_ruido(
    cliente: int,
    candidatas: VetorInteiro,
    residual: VetorInteiro,
    *,
    instancia: Instancia,
    gerador_aleatorio: random.Random,
) -> int:
    """Pick the facility with the lowest transport cost plus uniform noise.

    Ties go to the facility with more residual capacity.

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
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    int
        Chosen facility.
    """
    return min(
        candidatas.tolist(),
        key=lambda facilidade: (
            instancia.custos_transporte[cliente, facilidade]
            + gerador_aleatorio.uniform(0, RUIDO_MAXIMO),
            -residual[facilidade],
        ),
    )


# ---------------------------------------------------------------------------
# Customer order (Algorithm 1)
# ---------------------------------------------------------------------------


def _ordem_aleatoria(
    instancia: Instancia, tentativa: int, gerador_aleatorio: random.Random
) -> list[int]:
    """Customer order of a later attempt.

    Every third attempt serves larger demands first, with random ties; the
    others use a random order.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    tentativa : int
        Number of the attempt, from one on.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    list[int]
        Order in which customers are served.
    """
    if tentativa % 3 == 0:
        return sorted(
            range(instancia.numero_clientes),
            key=lambda cliente: (
                -instancia.demandas[cliente],
                gerador_aleatorio.random(),
            ),
        )
    ordem_clientes = list(range(instancia.numero_clientes))
    gerador_aleatorio.shuffle(ordem_clientes)
    return ordem_clientes


# ---------------------------------------------------------------------------
# Multi-start greedy heuristic (Algorithm 1)
# ---------------------------------------------------------------------------


def _buscar(instancia: Instancia, semente: int, registro: RegistroRodada) -> None:
    """Repeat greedy constructions until the run is stopped.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    semente : int
        Seed of the random number generator.
    registro : RegistroRodada
        Run record, which stops the loop at the deadline.
    """
    gerador_aleatorio = random.Random(semente)
    abertas_pela_razao = facilidades_abertas_por_razao(instancia)
    todas = np.ones(instancia.numero_facilidades, dtype=int)
    fim_abertura_minima = perf_counter() + FRACAO_ABERTURA_MINIMA * (
        registro.prazo - perf_counter()
    )
    ordem_prioritaria = sorted(
        range(instancia.numero_clientes),
        key=lambda cliente: (
            -len(instancia.conflitos[cliente]),
            -instancia.demandas[cliente],
            cliente,
        ),
    )

    for tentativa in count():
        registro.verificar_tempo_limite()
        disponiveis = (
            abertas_pela_razao if perf_counter() < fim_abertura_minima else todas
        )
        if tentativa == 0:
            ordem_clientes = ordem_prioritaria
            escolher = partial(_escolher_menor_transporte, instancia=instancia)
        else:
            ordem_clientes = _ordem_aleatoria(
                instancia, tentativa, gerador_aleatorio
            )
            escolher = partial(
                _escolher_com_ruido,
                instancia=instancia,
                gerador_aleatorio=gerador_aleatorio,
            )
        alocacao = construir_alocacao(
            instancia, disponiveis, ordem_clientes, escolher
        )
        if alocacao is not None:
            abertas = facilidades_usadas(alocacao)
            registro.avaliar(instancia, alocacao, abertas, inicial=True)


def executar_gulosa(
    instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run the multi-start greedy heuristic until the time limit.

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
        Best solution found and statistics of the run. Every solution is a
        construction, so the best cost equals the best initial cost.
    """
    return executar_rodada(_buscar, instancia, semente, limite_segundos)

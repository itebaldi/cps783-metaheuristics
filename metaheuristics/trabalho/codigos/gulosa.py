"""Multi-start greedy heuristic (Gulosa).

The first attempt serves the customers with more conflicts and larger demand
first, each one from the facility with the lowest transport cost. Later
attempts change the customer order and add random noise to the transport
cost, which yields different solutions. During the first third of the time
only the facilities opened by the fixed cost per capacity rule are
available; afterwards, all of them are.
"""

import random
from functools import partial
from itertools import count
from time import perf_counter

import numpy as np

from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import VetorInteiro
from metaheuristics.trabalho.codigos.utils import construir_alocacao
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_abertas_por_razao
from metaheuristics.trabalho.codigos.utils import facilidades_usadas

RUIDO_MAXIMO = 30.0
"""Upper bound of the uniform noise added to the transport cost."""

FRACAO_ABERTURA_MINIMA = 1 / 3
"""Fraction of the time that uses only the facilities opened by the rule."""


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
        registro.verificar_prazo()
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

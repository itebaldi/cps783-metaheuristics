"""GRASP with simulated annealing on the allocation matrix (GRASP + SA).

The construction and the neighbourhood are the same as in the GRASP. The
local search is replaced by a short simulated annealing: worse neighbours
may be accepted by the Metropolis criterion. The initial temperature is a
fraction of the cost of the constructed solution and decreases geometrically
at each step.
"""

import random
from itertools import count

import numpy as np

from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import aceita_metropolis
from metaheuristics.trabalho.codigos.utils import construir_solucao_grasp
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_abertas_por_razao
from metaheuristics.trabalho.codigos.utils import facilidades_usadas
from metaheuristics.trabalho.codigos.utils import vizinho_matricial

PASSOS_RECOZIMENTO = 120
"""Neighbours drawn in the simulated annealing of each restart."""

FATOR_TEMPERATURA_INICIAL = 0.05
"""Initial temperature as a fraction of the cost of the construction."""

FATOR_RESFRIAMENTO = 0.97
"""Factor applied to the temperature after each step."""

TEMPERATURA_MINIMA = 1e-12
"""Temperature below which the annealing stops."""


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
    return executar_rodada(_buscar, instancia, semente, limite_segundos)


def _buscar(instancia: Instancia, semente: int, registro: RegistroRodada) -> None:
    """Alternate GRASP constructions and short annealings until the run stops.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    semente : int
        Seed of the random number generator.
    registro : RegistroRodada
        Run record, which keeps the best solution and stops the loop at the
        deadline.
    """
    gerador_aleatorio = random.Random(semente)
    abertas_pela_razao = facilidades_abertas_por_razao(instancia)
    todas = np.ones(instancia.numero_facilidades, dtype=int)

    for reinicio in count():
        registro.verificar_prazo()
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

        for _passo in range(PASSOS_RECOZIMENTO):
            if temperatura <= TEMPERATURA_MINIMA:
                break
            vizinho = vizinho_matricial(
                instancia, alocacao, abertas, gerador_aleatorio
            )
            if vizinho is None:
                break
            alocacao_vizinha, abertas_vizinhas = vizinho
            custo_vizinho = registro.avaliar(
                instancia, alocacao_vizinha, abertas_vizinhas
            )
            variacao_custo = custo_vizinho - custo_atual
            if aceita_metropolis(variacao_custo, temperatura, gerador_aleatorio):
                alocacao, abertas = alocacao_vizinha, abertas_vizinhas
                custo_atual = custo_vizinho
            temperatura *= FATOR_RESFRIAMENTO

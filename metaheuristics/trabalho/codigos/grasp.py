"""GRASP on the allocation matrix.

Each restart builds a solution with a restricted candidate list (RCL), where
an unused facility also pays its fixed cost per unit of capacity. Restarts
alternate between the facilities opened by the fixed cost per capacity rule
and all facilities. A local search then draws neighbours (transfer, swap,
close or replace a facility) and accepts only those that lower the cost.
"""

import random
from itertools import count

import numpy as np

from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import construir_solucao_grasp
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_abertas_por_razao
from metaheuristics.trabalho.codigos.utils import facilidades_usadas
from metaheuristics.trabalho.codigos.utils import vizinho_matricial

PASSOS_BUSCA_LOCAL = 120
"""Neighbours drawn in the local search of each restart."""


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
    return executar_rodada(_buscar, instancia, semente, limite_segundos)


def _buscar(instancia: Instancia, semente: int, registro: RegistroRodada) -> None:
    """Alternate GRASP constructions and local searches until the run stops.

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

        for _passo in range(PASSOS_BUSCA_LOCAL):
            vizinho = vizinho_matricial(
                instancia, alocacao, abertas, gerador_aleatorio
            )
            if vizinho is None:
                break
            alocacao_vizinha, abertas_vizinhas = vizinho
            custo_vizinho = registro.avaliar(
                instancia, alocacao_vizinha, abertas_vizinhas
            )
            if custo_vizinho < custo_atual:
                alocacao, abertas = alocacao_vizinha, abertas_vizinhas
                custo_atual = custo_vizinho

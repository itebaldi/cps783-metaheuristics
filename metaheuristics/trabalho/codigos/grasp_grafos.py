"""GRASP with graphs (GRASP com grafos).

The search works on links instead of quantities: each facility has a set of
customers it may serve, and no set holds two customers in conflict. For a
given set of links, a min-cost flow on a transport network gives the best
allocation. Each restart builds the links with restricted candidate lists,
and the local search changes the links of one facility, or closes or
replaces a facility, accepting only moves that lower the cost.
"""

import random
from itertools import count

import numpy as np

from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import busca_local_ligacoes
from metaheuristics.trabalho.codigos.utils import construir_solucao_ligacoes
from metaheuristics.trabalho.codigos.utils import criar_grafo_conflitos
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_abertas_por_razao

PASSOS_BUSCA_LOCAL = 80
"""Neighbours drawn in the local search of each restart."""


def executar_grasp_grafos(
    instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run the GRASP with graphs until the time limit.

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
    """Alternate link constructions and local searches until the run stops.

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
    grafo_conflitos = criar_grafo_conflitos(instancia)
    clientes_com_demanda = np.flatnonzero(instancia.demandas).tolist()
    abertas_pela_razao = facilidades_abertas_por_razao(instancia)
    todas = np.ones(instancia.numero_facilidades, dtype=int)

    for reinicio in count():
        registro.verificar_prazo()
        disponiveis = abertas_pela_razao if reinicio % 2 == 0 else todas
        solucao = construir_solucao_ligacoes(
            instancia,
            grafo_conflitos,
            disponiveis,
            clientes_com_demanda,
            gerador_aleatorio,
        )
        if solucao is None:
            continue
        registro.registrar(
            solucao.custo, solucao.alocacao, solucao.abertas, inicial=True
        )
        busca_local_ligacoes(
            instancia,
            grafo_conflitos,
            solucao,
            clientes_com_demanda,
            PASSOS_BUSCA_LOCAL,
            gerador_aleatorio,
            registro,
        )

"""GRASP with simulated annealing and graphs (GRASP + SA com grafos).

The links, the transport network and the neighbourhood are the same as in
the GRASP with graphs. The local search is replaced by a short simulated
annealing with a fixed initial temperature: worse neighbours may be
accepted by the Metropolis criterion, and the temperature decreases
geometrically at each step.
"""

import random
from itertools import count

import numpy as np

from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import aceita_metropolis
from metaheuristics.trabalho.codigos.utils import construir_ligacoes_grasp
from metaheuristics.trabalho.codigos.utils import criar_grafo_conflitos
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_abertas_por_razao
from metaheuristics.trabalho.codigos.utils import resolver_rede_transporte
from metaheuristics.trabalho.codigos.utils import vizinho_ligacoes

PASSOS_RECOZIMENTO = 80
"""Neighbours drawn in the simulated annealing of each restart."""

TEMPERATURA_INICIAL = 100.0
"""Initial temperature of every annealing."""

FATOR_RESFRIAMENTO = 0.97
"""Factor applied to the temperature after each step."""

TEMPERATURA_MINIMA = 1e-12
"""Temperature below which the annealing stops."""


def executar_grasp_sa_grafos(
    instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run the GRASP with simulated annealing and graphs until the time limit.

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
    """Alternate link constructions and short annealings until the run stops.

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
    grafo_conflitos = criar_grafo_conflitos(instancia)
    clientes_com_demanda = np.flatnonzero(instancia.demandas).tolist()
    abertas_pela_razao = facilidades_abertas_por_razao(instancia)
    todas = np.ones(instancia.numero_facilidades, dtype=int)

    for reinicio in count():
        registro.verificar_prazo()
        disponiveis = abertas_pela_razao if reinicio % 2 == 0 else todas
        ligacoes = construir_ligacoes_grasp(
            instancia,
            grafo_conflitos,
            disponiveis,
            clientes_com_demanda,
            gerador_aleatorio,
        )
        if ligacoes is None:
            continue
        solucao = resolver_rede_transporte(instancia, grafo_conflitos, ligacoes)
        if solucao is None:
            continue
        alocacao, abertas, custo_atual = solucao
        registro.registrar(custo_atual, alocacao, abertas, inicial=True)
        temperatura = TEMPERATURA_INICIAL

        for _passo in range(PASSOS_RECOZIMENTO):
            if temperatura <= TEMPERATURA_MINIMA or not clientes_com_demanda:
                break
            novas_ligacoes = vizinho_ligacoes(
                instancia,
                grafo_conflitos,
                ligacoes,
                alocacao,
                abertas,
                clientes_com_demanda,
                gerador_aleatorio,
            )
            if novas_ligacoes is not None:
                vizinho = resolver_rede_transporte(
                    instancia, grafo_conflitos, novas_ligacoes
                )
                if vizinho is not None:
                    alocacao_vizinha, abertas_vizinhas, custo_vizinho = vizinho
                    registro.registrar(
                        custo_vizinho, alocacao_vizinha, abertas_vizinhas
                    )
                    variacao_custo = custo_vizinho - custo_atual
                    if aceita_metropolis(
                        variacao_custo, temperatura, gerador_aleatorio
                    ):
                        ligacoes = novas_ligacoes
                        alocacao, abertas = alocacao_vizinha, abertas_vizinhas
                        custo_atual = custo_vizinho
            temperatura *= FATOR_RESFRIAMENTO

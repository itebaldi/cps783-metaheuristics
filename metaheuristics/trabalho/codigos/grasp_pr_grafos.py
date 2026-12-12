"""GRASP with graphs and mixed path relinking.

After each local search, a guide from the elite pool supplies alternative
customer sets for the facilities. Copying an entire set preserves the
conflict constraints within that facility. A min-cost flow checks whether
the new links can carry all demand and gives the cost of the allocation.
The best feasible intermediate solution starts another local search.
"""

import random
from functools import partial
from itertools import count

import networkx as nx
import numpy as np

from metaheuristics.trabalho.codigos.grasp_grafos import PASSOS_BUSCA_LOCAL
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import Ligacoes
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import SolucaoElite
from metaheuristics.trabalho.codigos.utils import SolucaoLigacoes
from metaheuristics.trabalho.codigos.utils import atualizar_elite
from metaheuristics.trabalho.codigos.utils import busca_local_ligacoes
from metaheuristics.trabalho.codigos.utils import construir_solucao_ligacoes
from metaheuristics.trabalho.codigos.utils import criar_grafo_conflitos
from metaheuristics.trabalho.codigos.utils import executar_rodada
from metaheuristics.trabalho.codigos.utils import facilidades_abertas_por_razao
from metaheuristics.trabalho.codigos.utils import reconectar
from metaheuristics.trabalho.codigos.utils import resolver_rede_transporte
from metaheuristics.trabalho.codigos.utils import sortear_guia

TAMANHO_ELITE = 10
"""Maximum number of link states in the elite pool."""

DIFERENCA_MINIMA = 2
"""Minimum distance for a candidate that does not beat the best elite cost."""

PASSOS_RECONEXAO = 20
"""Maximum steps in each path relinking call."""

AMOSTRA_RECONEXAO = 8
"""Maximum moves sampled at each relinking step."""


def diferencas_ligacoes(a: Ligacoes, b: Ligacoes) -> list[int]:
    """List the facilities with different customer sets.

    Parameters
    ----------
    a, b : Ligacoes
        Link states of the same instance.

    Returns
    -------
    list of int
        Indices of the facilities where the links differ.
    """
    return [facilidade for facilidade, (x, y) in enumerate(zip(a, b)) if x != y]


def aplicar_ligacao(corrente: Ligacoes, alvo: Ligacoes, facilidade: int) -> Ligacoes:
    """Copy the target's links at one facility.

    Parameters
    ----------
    corrente, alvo : Ligacoes
        Current and target link states.
    facilidade : int
        Index of the facility whose customer set is copied.

    Returns
    -------
    Ligacoes
        Link state after replacing the chosen customer set.
    """
    return corrente[:facilidade] + (alvo[facilidade],) + corrente[facilidade + 1 :]


def distancia_ligacoes(a: Ligacoes, b: Ligacoes) -> int:
    """Count the facilities with different customer sets.

    Parameters
    ----------
    a, b : Ligacoes
        Link states of the same instance.

    Returns
    -------
    int
        Number of facilities where the links differ.
    """
    return sum(x != y for x, y in zip(a, b))


def _avaliar_ligacoes(
    ligacoes: Ligacoes,
    *,
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    registro: RegistroRodada,
) -> int | None:
    """Solve and record a relinking candidate, or check the deadline on failure."""
    solucao = resolver_rede_transporte(instancia, grafo_conflitos, ligacoes)
    if solucao is None:
        registro.verificar_prazo()
        return None
    alocacao, abertas, custo = solucao
    return registro.registrar(custo, alocacao, abertas)


def _buscar(instancia: Instancia, semente: int, registro: RegistroRodada) -> None:
    """Run GRASP restarts and relink each local optimum with an elite guide."""
    gerador_aleatorio = random.Random(semente)
    grafo_conflitos = criar_grafo_conflitos(instancia)
    clientes_com_demanda = np.flatnonzero(instancia.demandas).tolist()
    abertas_pela_razao = facilidades_abertas_por_razao(instancia)
    todas = np.ones(instancia.numero_facilidades, dtype=int)
    elite: list[SolucaoElite[Ligacoes]] = []
    avaliar = partial(
        _avaliar_ligacoes,
        instancia=instancia,
        grafo_conflitos=grafo_conflitos,
        registro=registro,
    )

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
        solucao = busca_local_ligacoes(
            instancia,
            grafo_conflitos,
            solucao,
            clientes_com_demanda,
            PASSOS_BUSCA_LOCAL,
            gerador_aleatorio,
            registro,
        )

        otimo = SolucaoElite(solucao.ligacoes, solucao.custo)
        candidatas = [otimo]
        guia = sortear_guia(
            elite, otimo.estado, distancia_ligacoes, gerador_aleatorio
        )
        if guia is not None:
            religada = reconectar(
                otimo,
                guia,
                diferencas_ligacoes,
                aplicar_ligacao,
                avaliar,
                PASSOS_RECONEXAO,
                AMOSTRA_RECONEXAO,
                gerador_aleatorio,
            )
            if religada is not None:
                # Recover the allocation of the already recorded solution.
                registro.verificar_prazo()
                refeita = resolver_rede_transporte(
                    instancia, grafo_conflitos, religada.estado
                )
                registro.verificar_prazo()
                if refeita is not None:
                    solucao = busca_local_ligacoes(
                        instancia,
                        grafo_conflitos,
                        SolucaoLigacoes(religada.estado, *refeita),
                        clientes_com_demanda,
                        PASSOS_BUSCA_LOCAL,
                        gerador_aleatorio,
                        registro,
                    )
                    candidatas.append(SolucaoElite(solucao.ligacoes, solucao.custo))
        for candidata in candidatas:
            atualizar_elite(
                elite, candidata, distancia_ligacoes, TAMANHO_ELITE, DIFERENCA_MINIMA
            )


def executar_grasp_pr_grafos(
    instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run GRASP with graphs and path relinking until the time limit.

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

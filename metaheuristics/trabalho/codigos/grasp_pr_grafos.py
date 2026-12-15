"""GRASP with graphs and mixed path relinking.

Final article: Section 7.1, "Path-relinking aplicado ao GRASP",
Algorithm 2 (Appendix A).

After each local search, a guide from the elite pool supplies alternative
customer sets for the facilities. Copying an entire set preserves the
conflict constraints within that facility. A min-cost flow checks whether
the new links can carry all demand and gives the cost of the allocation.
The best feasible intermediate solution starts another local search.

Correspondence with the article
-------------------------------
- ``diferencas_ligacoes`` and ``distancia_ligacoes`` compare the facility
  sets L_j. ``aplicar_ligacao`` copies one set from the guide.
- ``_reconectar_ligacoes`` evaluates each intermediate through
  ``grasp_grafos.fluxo_minimo`` and retains the best feasible allocation.
- ``_buscar`` runs the restarts and the second local search. It offers
  the local optima to the elite pool after trying to relink with a guide
  from the existing pool. ``executar_grasp_pr_grafos`` runs this variant.
"""

import random
from itertools import count

import networkx as nx
import numpy as np

from metaheuristics.trabalho.codigos.construtiva import facilidades_abertas_por_razao
from metaheuristics.trabalho.codigos.grasp_grafos import PASSOS_BUSCA_LOCAL
from metaheuristics.trabalho.codigos.grasp_grafos import Ligacoes
from metaheuristics.trabalho.codigos.grasp_grafos import SolucaoLigacoes
from metaheuristics.trabalho.codigos.grasp_grafos import busca_local_ligacoes
from metaheuristics.trabalho.codigos.grasp_grafos import construir_solucao_ligacoes
from metaheuristics.trabalho.codigos.grasp_grafos import criar_grafo_conflitos
from metaheuristics.trabalho.codigos.grasp_grafos import fluxo_minimo
from metaheuristics.trabalho.codigos.path_relinking import SolucaoElite
from metaheuristics.trabalho.codigos.path_relinking import atualizar_elite
from metaheuristics.trabalho.codigos.path_relinking import reconectar
from metaheuristics.trabalho.codigos.path_relinking import sortear_guia
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import executar_rodada

TAMANHO_ELITE = 10
"""Maximum number of link states in the elite pool."""

DIFERENCA_MINIMA = 2
"""Minimum distance for a candidate that does not beat the best elite cost."""

PASSOS_RECONEXAO = 20
"""Maximum steps in each path relinking call."""

AMOSTRA_RECONEXAO = 8
"""Maximum moves sampled at each relinking step."""


# ---------------------------------------------------------------------------
# Link representation and moves (Section 7.1)
# ---------------------------------------------------------------------------


def diferencas_ligacoes(
    primeiras_ligacoes: Ligacoes, segundas_ligacoes: Ligacoes
) -> list[int]:
    """List the facilities with different customer sets.

    Parameters
    ----------
    primeiras_ligacoes : Ligacoes
        First link state.
    segundas_ligacoes : Ligacoes
        Second link state of the same instance.

    Returns
    -------
    list of int
        Indices of the facilities where the links differ.
    """
    return [
        facilidade
        for facilidade, (clientes_na_primeira, clientes_na_segunda) in enumerate(
            zip(primeiras_ligacoes, segundas_ligacoes)
        )
        if clientes_na_primeira != clientes_na_segunda
    ]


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


def distancia_ligacoes(
    primeiras_ligacoes: Ligacoes, segundas_ligacoes: Ligacoes
) -> int:
    """Count the facilities with different customer sets.

    Parameters
    ----------
    primeiras_ligacoes : Ligacoes
        First link state.
    segundas_ligacoes : Ligacoes
        Second link state of the same instance.

    Returns
    -------
    int
        Number of facilities where the links differ.
    """
    return sum(
        clientes_na_primeira != clientes_na_segunda
        for clientes_na_primeira, clientes_na_segunda in zip(
            primeiras_ligacoes, segundas_ligacoes
        )
    )


# ---------------------------------------------------------------------------
# Relinking and local search (Section 7.1, Algorithm 2)
# ---------------------------------------------------------------------------


def _reconectar_ligacoes(
    otimo: SolucaoElite[Ligacoes],
    guia: SolucaoElite[Ligacoes],
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    gerador_aleatorio: random.Random,
    registro: RegistroRodada,
) -> SolucaoLigacoes | None:
    """Relink two states and retain the allocation of the best intermediate."""
    melhor: SolucaoLigacoes | None = None

    def avaliar(ligacoes: Ligacoes) -> int | None:
        """Record a feasible candidate and retain the best allocation."""
        nonlocal melhor
        solucao = fluxo_minimo(instancia, grafo_conflitos, ligacoes)
        if solucao is None:
            registro.verificar_tempo_limite()
            return None
        alocacao, abertas, custo = solucao
        registro.registrar(custo, alocacao, abertas)
        # Match the relinking engine's strict improvement rule, including ties.
        if melhor is None or custo < melhor.custo:
            melhor = SolucaoLigacoes(ligacoes, alocacao, abertas, custo)
        return custo

    reconectar(
        otimo,
        guia,
        diferencas_ligacoes,
        aplicar_ligacao,
        avaliar,
        PASSOS_RECONEXAO,
        AMOSTRA_RECONEXAO,
        gerador_aleatorio,
    )
    return melhor


def _buscar(instancia: Instancia, semente: int, registro: RegistroRodada) -> None:
    """Run GRASP restarts and relink each local optimum with an elite guide."""
    gerador_aleatorio = random.Random(semente)
    grafo_conflitos = criar_grafo_conflitos(instancia)
    clientes_com_demanda = np.flatnonzero(instancia.demandas).tolist()
    abertas_pela_razao = facilidades_abertas_por_razao(instancia)
    todas = np.ones(instancia.numero_facilidades, dtype=int)
    elite: list[SolucaoElite[Ligacoes]] = []

    for reinicio in count():
        registro.verificar_tempo_limite()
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
            religada = _reconectar_ligacoes(
                otimo,
                guia,
                instancia,
                grafo_conflitos,
                gerador_aleatorio,
                registro,
            )
            if religada is not None:
                registro.verificar_tempo_limite()
                solucao = busca_local_ligacoes(
                    instancia,
                    grafo_conflitos,
                    religada,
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

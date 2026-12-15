"""GRASP with graphs, with and without simulated annealing.

Article: Section 6.2 (subsec:grasp_sa_grafos), "GRASP com Grafos, com e
sem Simulated Annealing", Algorithm 3 (alg:grasp-sa-grafos) and
Figure 4 (fig:grasp-grafos).

Each facility has a conflict-free set of customers it may serve. The local
search changes the links and evaluates them with a min-cost flow, accepting
improvements or applying the Metropolis criterion with simulated annealing.

Correspondence with the article
-------------------------------
- ``Ligacoes`` represents the configuration A, with one A_j per facility.
  ``criar_grafo_conflitos`` builds G_c from Section 3.
- ``fluxo_minimo`` implements "FluxoMínimo" (Algorithm 3, Figure 4)
  through ``network_simplex``.
- For the initial links and "AmpliarLigações" (Figure 4a and 4b),
  ``_ArcosCandidatos`` and
  ``_construir_ligacoes`` use ``ALPHA_ARCOS`` ("com o mesmo α" as
  ``grasp.ALPHA_CONSTRUCAO``). ``construir_solucao_ligacoes`` builds
  and evaluates the links as a ``SolucaoLigacoes``.
- Among the moves on A_j (Figure 4c), ``_propor_ligacoes`` closes a facility with
  probability 1/5, removes a link with 1/5 and adds a link with 3/5.
- When the "movimento de vizinhança" closes or replaces a facility,
  ``_reparar_ligacoes`` updates the links after ``grasp.fechar_ou_trocar``.
- In local search (Figure 4d and 4e), ``_vizinho_ligacoes`` and
  ``busca_local_ligacoes`` use ``PASSOS_BUSCA_LOCAL`` (80) and
  ``TEMPERATURA_INICIAL`` (T₀ = 100), with β and the acceptance criterion
  from ``grasp``.
- ``_buscar`` uses ``usar_sa`` for both variants of Algorithm 3.
  Entry points are ``executar_grasp_grafos`` and ``executar_grasp_sa_grafos``.
"""

import random
from bisect import bisect_right
from dataclasses import dataclass
from functools import partial
from itertools import count

import networkx as nx
import numpy as np

from metaheuristics.trabalho.codigos.construtiva import facilidades_abertas_por_razao
from metaheuristics.trabalho.codigos.grasp import ALPHA_CONSTRUCAO
from metaheuristics.trabalho.codigos.grasp import FATOR_RESFRIAMENTO
from metaheuristics.trabalho.codigos.grasp import PROBABILIDADE_FECHAMENTO
from metaheuristics.trabalho.codigos.grasp import TEMPERATURA_MINIMA
from metaheuristics.trabalho.codigos.grasp import Reparo
from metaheuristics.trabalho.codigos.grasp import aceita_metropolis
from metaheuristics.trabalho.codigos.grasp import construir_solucao_grasp
from metaheuristics.trabalho.codigos.grasp import fechar_ou_trocar
from metaheuristics.trabalho.codigos.utils import Alocacao
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import RegistroRodada
from metaheuristics.trabalho.codigos.utils import ResultadoRodada
from metaheuristics.trabalho.codigos.utils import VetorInteiro
from metaheuristics.trabalho.codigos.utils import executar_rodada

ALPHA_ARCOS = ALPHA_CONSTRUCAO
"""Width α of the restricted list of new links; the same α as Section 6.1."""

PASSOS_BUSCA_LOCAL = 80
"""Maximum of 80 neighbours drawn per restart (Algorithm 3)."""

TEMPERATURA_INICIAL = 100.0
"""Initial temperature T₀ = 100 for every annealing."""


Ligacoes = tuple[frozenset[int], ...]
"""For each facility, the set of customers it is allowed to serve."""


class _ArcosCandidatos:
    """Candidate links (facility, customer) grouped by transport cost.

    Parameters
    ----------
    arcos_por_custo : dict[int, list[tuple[int, int]]]
        Candidate arcs, keyed by their transport cost.
    """

    def __init__(self, arcos_por_custo: dict[int, list[tuple[int, int]]]) -> None:
        """Index the position of each arc and sort the costs."""
        self.arcos_por_custo = arcos_por_custo
        self.posicoes = {
            arco: posicao
            for arcos in arcos_por_custo.values()
            for posicao, arco in enumerate(arcos)
        }
        self.custos_ordenados = sorted(arcos_por_custo)

    def __bool__(self) -> bool:
        """Whether any candidate arc is left.

        Returns
        -------
        bool
            True while at least one arc remains.
        """
        return bool(self.arcos_por_custo)

    def sortear(
        self, alpha: float, gerador_aleatorio: random.Random
    ) -> tuple[int, int]:
        """Draw an arc from the restricted list of cheapest costs.

        The list keeps the costs within ``alpha`` of the range between the
        cheapest and the most expensive arc. A cost is drawn with weight equal
        to its number of arcs, then one of its arcs is drawn uniformly.

        Parameters
        ----------
        alpha : float
            Width of the list, from 0 to 1.
        gerador_aleatorio : random.Random
            Random number generator.

        Returns
        -------
        tuple[int, int]
            The drawn arc, as (facility, customer).
        """
        menor_custo, maior_custo = (
            self.custos_ordenados[0],
            self.custos_ordenados[-1],
        )
        limite = menor_custo + alpha * (maior_custo - menor_custo)
        custos_na_lista = self.custos_ordenados[
            : bisect_right(self.custos_ordenados, limite)
        ]
        pesos = [len(self.arcos_por_custo[custo]) for custo in custos_na_lista]
        custo = gerador_aleatorio.choices(custos_na_lista, weights=pesos)[0]
        return gerador_aleatorio.choice(self.arcos_por_custo[custo])

    def retirar(self, arco: tuple[int, int], custo: int) -> None:
        """Remove an arc, if it is still a candidate.

        Parameters
        ----------
        arco : tuple[int, int]
            Arc as (facility, customer).
        custo : int
            Transport cost of the arc.
        """
        posicao = self.posicoes.pop(arco, None)
        if posicao is None:
            return
        arcos = self.arcos_por_custo[custo]
        ultimo_arco = arcos.pop()
        if posicao < len(arcos):
            arcos[posicao] = ultimo_arco
            self.posicoes[ultimo_arco] = posicao
        if not arcos:
            del self.arcos_por_custo[custo]
            indice = bisect_right(self.custos_ordenados, custo) - 1
            self.custos_ordenados.pop(indice)


@dataclass(eq=False)
class SolucaoLigacoes:
    """Links and their solution on the transport network.

    Attributes
    ----------
    ligacoes : Ligacoes
        Customers each facility may serve.
    alocacao : Alocacao
        Cheapest allocation using these links.
    abertas : VetorInteiro
        Binary vector of open facilities.
    custo : int
        Total cost of the solution.
    """

    ligacoes: Ligacoes
    alocacao: Alocacao
    abertas: VetorInteiro
    custo: int


# ---------------------------------------------------------------------------
# Links and conflict graph (Algorithm 3)
# ---------------------------------------------------------------------------


def criar_grafo_conflitos(instancia: Instancia) -> nx.Graph:
    """Build the conflict graph.

    Parameters
    ----------
    instancia : Instancia
        Problem data.

    Returns
    -------
    nx.Graph
        One vertex per customer and one edge per conflicting pair.
    """
    grafo = nx.Graph()
    grafo.add_nodes_from(range(instancia.numero_clientes))
    grafo.add_edges_from(instancia.pares_conflitantes)
    return grafo


# ---------------------------------------------------------------------------
# Min-cost flow (Algorithm 3, "FluxoMínimo"; Figure 4)
# ---------------------------------------------------------------------------


def fluxo_minimo(
    instancia: Instancia, grafo_conflitos: nx.Graph, ligacoes: Ligacoes
) -> tuple[Alocacao, VetorInteiro, int] | None:
    """Find the cheapest transport that uses only the given links.

    A facility is open when it has at least one link. The network has a
    source that supplies the total demand, an arc from the source to each
    open facility with its capacity, and an arc from each facility to each
    linked customer with the transport cost. The min-cost flow gives the best
    allocation for these links.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    grafo_conflitos : nx.Graph
        Conflict graph of the customers.
    ligacoes : Ligacoes
        Customers each facility may serve; no facility may link two customers
        in conflict.

    Returns
    -------
    tuple[Alocacao, VetorInteiro, int] | None
        Allocation, open facilities and total cost, or None when the links
        cannot carry the whole demand.

    Raises
    ------
    ValueError
        If there is not one set per facility or a set holds a conflict.
    """
    if len(ligacoes) != instancia.numero_facilidades:
        raise ValueError("Informe um conjunto de ligações por facilidade.")
    for atendidos in ligacoes:
        for cliente in atendidos:
            if cliente not in grafo_conflitos or not atendidos.isdisjoint(
                grafo_conflitos[cliente]
            ):
                raise ValueError(
                    "As ligações têm um cliente inválido ou um conflito."
                )

    abertas = np.array([int(bool(atendidos)) for atendidos in ligacoes], dtype=int)
    demanda_total = int(instancia.demandas.sum())
    clientes_ligados = set().union(*ligacoes)
    sem_ligacao = any(
        demanda > 0 and cliente not in clientes_ligados
        for cliente, demanda in enumerate(instancia.demandas.tolist())
    )
    if int(instancia.capacidades @ abertas) < demanda_total or sem_ligacao:
        return None

    fonte = ("fonte", 0)
    rede = nx.DiGraph()
    rede.add_node(fonte, demand=-demanda_total)
    rede.add_nodes_from(
        (("cliente", cliente), {"demand": demanda})
        for cliente, demanda in enumerate(instancia.demandas.tolist())
    )
    for facilidade, atendidos in enumerate(ligacoes):
        if not atendidos:
            continue
        no_facilidade = ("facilidade", facilidade)
        rede.add_edge(
            fonte,
            no_facilidade,
            capacity=int(instancia.capacidades[facilidade]),
            weight=0,
        )
        for cliente in sorted(atendidos):
            rede.add_edge(
                no_facilidade,
                ("cliente", cliente),
                capacity=int(instancia.demandas[cliente]),
                weight=int(instancia.custos_transporte[cliente, facilidade]),
            )

    try:
        custo_transporte, fluxo = nx.network_simplex(rede)
    except nx.NetworkXUnfeasible:
        return None

    alocacao = np.zeros(
        (instancia.numero_clientes, instancia.numero_facilidades), dtype=int
    )
    for facilidade, atendidos in enumerate(ligacoes):
        for cliente in atendidos:
            alocacao[cliente, facilidade] = fluxo[("facilidade", facilidade)][
                ("cliente", cliente)
            ]
    custo_total = int(custo_transporte) + int(instancia.custos_fixos @ abertas)
    return alocacao, abertas, custo_total


# ---------------------------------------------------------------------------
# Initial links (Algorithm 3, "AmpliarLigações"; Figure 4a and 4b)
# ---------------------------------------------------------------------------


def _construir_ligacoes(
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    disponiveis: VetorInteiro,
    clientes_com_demanda: list[int],
    gerador_aleatorio: random.Random,
) -> Ligacoes | None:
    """GRASP construction of the links of each facility.

    The links start as the customers served by
    ``grasp.construir_solucao_grasp``. Then
    new links are added from the used facilities to other customers, drawn
    from a restricted list of the cheapest arcs, until no arc that respects
    the conflicts is left.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    grafo_conflitos : nx.Graph
        Conflict graph of the customers.
    disponiveis : VetorInteiro
        Binary vector of the facilities that may be used.
    clientes_com_demanda : list[int]
        Customers with positive demand.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Ligacoes | None
        Links of each facility, or None when the construction gets stuck.
    """
    alocacao = construir_solucao_grasp(
        instancia, disponiveis, clientes_com_demanda, gerador_aleatorio
    )
    if alocacao is None:
        return None

    ligacoes = [
        set(np.flatnonzero(alocacao[:, facilidade]).tolist())
        for facilidade in range(instancia.numero_facilidades)
    ]
    arcos_por_custo: dict[int, list[tuple[int, int]]] = {}
    for facilidade, atendidos in enumerate(ligacoes):
        if not atendidos:
            continue
        proibidos = atendidos.union(
            *(grafo_conflitos[cliente] for cliente in atendidos)
        )
        for cliente in clientes_com_demanda:
            if cliente not in proibidos:
                custo = int(instancia.custos_transporte[cliente, facilidade])
                arcos_por_custo.setdefault(custo, []).append((facilidade, cliente))

    arcos = _ArcosCandidatos(arcos_por_custo)
    while arcos:
        facilidade, cliente = arcos.sortear(ALPHA_ARCOS, gerador_aleatorio)
        ligacoes[facilidade].add(cliente)
        for removido in (cliente, *grafo_conflitos[cliente]):
            custo = int(instancia.custos_transporte[removido, facilidade])
            arcos.retirar((facilidade, removido), custo)

    return tuple(frozenset(atendidos) for atendidos in ligacoes)


def construir_solucao_ligacoes(
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    disponiveis: VetorInteiro,
    clientes_com_demanda: list[int],
    gerador_aleatorio: random.Random,
) -> SolucaoLigacoes | None:
    """Build GRASP links and solve their transport network.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    grafo_conflitos : nx.Graph
        Conflict graph of the customers.
    disponiveis : VetorInteiro
        Binary vector of facilities available to the construction.
    clientes_com_demanda : list[int]
        Customers with positive demand.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    SolucaoLigacoes | None
        Unrecorded solution, or None if the construction or the flow fails.
    """
    ligacoes = _construir_ligacoes(
        instancia,
        grafo_conflitos,
        disponiveis,
        clientes_com_demanda,
        gerador_aleatorio,
    )
    if ligacoes is None:
        return None
    solucao = fluxo_minimo(instancia, grafo_conflitos, ligacoes)
    if solucao is None:
        return None
    return SolucaoLigacoes(ligacoes, *solucao)


# ---------------------------------------------------------------------------
# Moves on A_j (Algorithm 3; Figure 4c)
# ---------------------------------------------------------------------------


def _propor_ligacoes(
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    ligacoes: Ligacoes,
    clientes_com_demanda: list[int],
    gerador_aleatorio: random.Random,
) -> Ligacoes | None:
    """Change the links of one random facility.

    One move out of five empties the facility, which closes it. One removes a
    random customer from it. The other three add a random customer and drop
    the customers in conflict with it.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    grafo_conflitos : nx.Graph
        Conflict graph of the customers.
    ligacoes : Ligacoes
        Current links.
    clientes_com_demanda : list[int]
        Customers with positive demand.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Ligacoes | None
        New links, or None when the move changes nothing.
    """
    facilidade = gerador_aleatorio.randrange(instancia.numero_facilidades)
    if instancia.capacidades[facilidade] == 0 or not clientes_com_demanda:
        return None

    atendidos = ligacoes[facilidade]
    movimento = gerador_aleatorio.randrange(5)
    if movimento == 0:
        novos_atendidos: frozenset[int] = frozenset()
    elif movimento == 1:
        if not atendidos:
            return None
        removido = gerador_aleatorio.choice(sorted(atendidos))
        novos_atendidos = atendidos - {removido}
    else:
        adicionado = gerador_aleatorio.choice(clientes_com_demanda)
        conflitantes = frozenset(grafo_conflitos[adicionado])
        novos_atendidos = (atendidos - conflitantes) | {adicionado}

    if novos_atendidos == atendidos:
        return None
    return ligacoes[:facilidade] + (novos_atendidos,) + ligacoes[facilidade + 1 :]


# ---------------------------------------------------------------------------
# Close or replace on the links (Algorithm 3, "movimento de vizinhança")
# ---------------------------------------------------------------------------


def _reparar_ligacoes(
    grafo_conflitos: nx.Graph, ligacoes: Ligacoes, reparo: Reparo
) -> Ligacoes:
    """Update the links after a facility is closed or replaced.

    ``grasp.fechar_ou_trocar`` determines the repair. The closed facility
    loses all links. Each facility that received load
    keeps the customers it now serves, plus its old links that do not
    conflict with them.

    Parameters
    ----------
    grafo_conflitos : nx.Graph
        Conflict graph of the customers.
    ligacoes : Ligacoes
        Links before the move.
    reparo : Reparo
        Result of the close or replace move.

    Returns
    -------
    Ligacoes
        Links after the move.
    """
    novas_ligacoes = list(ligacoes)
    novas_ligacoes[reparo.fechada] = frozenset()
    for facilidade in reparo.destinos_afetados:
        obrigatorios = frozenset(
            np.flatnonzero(reparo.alocacao[:, facilidade]).tolist()
        )
        proibidos: set[int] = set().union(
            *(grafo_conflitos[cliente] for cliente in obrigatorios)
        )
        novas_ligacoes[facilidade] = obrigatorios | (
            ligacoes[facilidade] - proibidos
        )
    return tuple(novas_ligacoes)


# ---------------------------------------------------------------------------
# Neighbour and local search (Algorithm 3; Figure 4d and 4e)
# ---------------------------------------------------------------------------


def _vizinho_ligacoes(
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    ligacoes: Ligacoes,
    alocacao: Alocacao,
    abertas: VetorInteiro,
    clientes_com_demanda: list[int],
    gerador_aleatorio: random.Random,
) -> Ligacoes | None:
    """Draw a neighbour of the GRASP with graphs.

    With probability ``PROBABILIDADE_FECHAMENTO``, a facility is closed or
    replaced on the current allocation and the links are repaired. Otherwise,
    or if that fails, the links of one facility are changed.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    grafo_conflitos : nx.Graph
        Conflict graph of the customers.
    ligacoes : Ligacoes
        Current links.
    alocacao : Alocacao
        Allocation given by the flow on the current links.
    abertas : VetorInteiro
        Binary vector of open facilities.
    clientes_com_demanda : list[int]
        Customers with positive demand.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    Ligacoes | None
        New links, or None when the drawn move changes nothing.
    """
    if gerador_aleatorio.random() < PROBABILIDADE_FECHAMENTO:
        reparo = fechar_ou_trocar(instancia, alocacao, abertas, gerador_aleatorio)
        if reparo is not None:
            return _reparar_ligacoes(grafo_conflitos, ligacoes, reparo)
    return _propor_ligacoes(
        instancia, grafo_conflitos, ligacoes, clientes_com_demanda, gerador_aleatorio
    )


def busca_local_ligacoes(
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    solucao: SolucaoLigacoes,
    clientes_com_demanda: list[int],
    passos: int,
    gerador_aleatorio: random.Random,
    registro: RegistroRodada,
    temperatura_inicial: float | None = None,
) -> SolucaoLigacoes:
    """Search the link neighbourhood, optionally using simulated annealing.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    grafo_conflitos : nx.Graph
        Conflict graph of the customers.
    solucao : SolucaoLigacoes
        Starting solution.
    clientes_com_demanda : list[int]
        Customers with positive demand.
    passos : int
        Maximum number of neighbours to draw.
    gerador_aleatorio : random.Random
        Random number generator.
    registro : RegistroRodada
        Run record for feasible neighbours.
    temperatura_inicial : float | None, optional
        Initial temperature for simulated annealing. With None, accept only
        improvements. When enabled, cooling occurs after each step.

    Returns
    -------
    SolucaoLigacoes
        Current solution at the end of the local search. With simulated
        annealing, the best solution is kept in the run record.

    Raises
    ------
    FimDaRodada
        When a feasible evaluation reaches the deadline.
    """
    ligacoes = solucao.ligacoes
    alocacao, abertas, custo_atual = solucao.alocacao, solucao.abertas, solucao.custo
    usar_sa = temperatura_inicial is not None
    temperatura = temperatura_inicial if temperatura_inicial is not None else 0.0
    for _passo in range(passos):
        if not clientes_com_demanda or (
            usar_sa and temperatura <= TEMPERATURA_MINIMA
        ):
            break
        novas_ligacoes = _vizinho_ligacoes(
            instancia,
            grafo_conflitos,
            ligacoes,
            alocacao,
            abertas,
            clientes_com_demanda,
            gerador_aleatorio,
        )
        vizinho = (
            None
            if novas_ligacoes is None
            else fluxo_minimo(instancia, grafo_conflitos, novas_ligacoes)
        )
        if vizinho is not None:
            alocacao_vizinha, abertas_vizinhas, custo_vizinho = vizinho
            registro.registrar(custo_vizinho, alocacao_vizinha, abertas_vizinhas)
            variacao_custo = custo_vizinho - custo_atual
            aceita = (
                aceita_metropolis(variacao_custo, temperatura, gerador_aleatorio)
                if usar_sa
                else variacao_custo < 0
            )
            if aceita:
                ligacoes = novas_ligacoes
                alocacao, abertas = alocacao_vizinha, abertas_vizinhas
                custo_atual = custo_vizinho
        if usar_sa:
            temperatura *= FATOR_RESFRIAMENTO
    return SolucaoLigacoes(ligacoes, alocacao, abertas, custo_atual)


# ---------------------------------------------------------------------------
# GRASP with graphs, with and without SA (Algorithm 3)
# ---------------------------------------------------------------------------


def _buscar(
    instancia: Instancia, semente: int, registro: RegistroRodada, *, usar_sa: bool
) -> None:
    """Alternate link constructions and local searches until the run stops.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    semente : int
        Seed of the random number generator.
    registro : RegistroRodada
        Run record, which stops the loop at the deadline.
    usar_sa : bool
        Whether to use simulated annealing during the local search.
    """
    gerador_aleatorio = random.Random(semente)
    grafo_conflitos = criar_grafo_conflitos(instancia)
    clientes_com_demanda = np.flatnonzero(instancia.demandas).tolist()
    abertas_pela_razao = facilidades_abertas_por_razao(instancia)
    todas = np.ones(instancia.numero_facilidades, dtype=int)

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
        busca_local_ligacoes(
            instancia,
            grafo_conflitos,
            solucao,
            clientes_com_demanda,
            PASSOS_BUSCA_LOCAL,
            gerador_aleatorio,
            registro,
            temperatura_inicial=TEMPERATURA_INICIAL if usar_sa else None,
        )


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
    return executar_rodada(
        partial(_buscar, usar_sa=False), instancia, semente, limite_segundos
    )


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
    return executar_rodada(
        partial(_buscar, usar_sa=True), instancia, semente, limite_segundos
    )

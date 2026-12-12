"""Shared building blocks for the CFLP heuristics with conflicting customers.

Every method in this package solves the same problem. Each customer must
receive its whole demand, possibly split among several facilities. A
facility serves at most its capacity and pays its fixed cost when it is open.
Two customers in conflict can never be served by the same facility.

A solution is stored as an allocation matrix, with one row per customer and
one column per facility, holding the quantity sent from each facility to each
customer. A binary vector marks the open facilities.

This module holds what more than one method uses:

- reading and validating an instance, computing and checking a solution;
- the greedy construction, shared by every method through a choice rule;
- the matrix neighbourhood of the GRASP (transfer, swap, close or replace);
- the graph tools of the GRASP with graphs (conflict graph, min-cost flow);
- the Metropolis acceptance of the simulated annealing;
- mixed path relinking and its elite pool;
- the run control, with a cooperative time limit.
"""

import math
import random
import re
from bisect import bisect_right
from collections.abc import Callable
from collections.abc import Iterable
from dataclasses import dataclass
from dataclasses import field
from functools import partial
from pathlib import Path
from time import perf_counter
from typing import Generic
from typing import TypeVar

import networkx as nx
import numpy as np
from numpy.typing import NDArray

VetorInteiro = NDArray[np.int_]
"""One-dimensional integer array (capacities, demands, open facilities...)."""

Alocacao = NDArray[np.int_]
"""Integer matrix with one row per customer and one column per facility."""

Ligacoes = tuple[frozenset[int], ...]
"""For each facility, the set of customers it is allowed to serve."""

EscolhaFacilidade = Callable[[int, VetorInteiro, VetorInteiro], int]
"""Rule that picks a facility, given the customer, candidates and residuals."""

ALPHA_CONSTRUCAO = 0.05
"""Width of the restricted candidate list (RCL) in the GRASP construction."""

ALPHA_ARCOS = 0.05
"""Width of the restricted list of new links in the GRASP with graphs."""

PROBABILIDADE_FECHAMENTO = 0.25
"""Chance of trying to close or replace a facility before other moves."""

AMOSTRA_ORIGENS = 4
"""Number of open facilities sampled when choosing one to close."""

AMOSTRA_DESTINOS = 8
"""Number of closed facilities sampled when choosing a replacement."""

MAXIMO_TENTATIVAS_TRANSFERENCIA = 30
"""Attempts to find a feasible transfer or swap before giving up."""


# ---------------------------------------------------------------------------
# Instance
# ---------------------------------------------------------------------------


@dataclass(eq=False)
class Instancia:
    """Data of a CFLP instance with conflicting customers.

    Parameters
    ----------
    capacidades : VetorInteiro
        Capacity of each facility.
    custos_fixos : VetorInteiro
        Fixed opening cost of each facility.
    demandas : VetorInteiro
        Demand of each customer.
    custos_transporte : Alocacao
        Unit transport cost, with one row per customer and one column per
        facility.
    pares_conflitantes : tuple[tuple[int, int], ...]
        Pairs of customers, indexed from zero, that cannot share a facility.

    Attributes
    ----------
    conflitos : tuple[frozenset[int], ...]
        For each customer, the customers in conflict with it.
    indices_conflitos : tuple[VetorInteiro, ...]
        The same sets as sorted index arrays, ready for numpy indexing.

    Raises
    ------
    ValueError
        If the sizes disagree, a value is negative, the total capacity is
        below the total demand or a conflicting pair is invalid.
    """

    capacidades: VetorInteiro
    custos_fixos: VetorInteiro
    demandas: VetorInteiro
    custos_transporte: Alocacao
    pares_conflitantes: tuple[tuple[int, int], ...]
    conflitos: tuple[frozenset[int], ...] = field(init=False)
    indices_conflitos: tuple[VetorInteiro, ...] = field(init=False)

    def __post_init__(self) -> None:
        """Convert the arrays, validate the data and index the conflicts."""
        self.capacidades = np.asarray(self.capacidades, dtype=int)
        self.custos_fixos = np.asarray(self.custos_fixos, dtype=int)
        self.demandas = np.asarray(self.demandas, dtype=int)
        self.custos_transporte = np.asarray(self.custos_transporte, dtype=int)
        _validar_instancia(self)

        conflitos_por_cliente: list[set[int]] = [
            set() for _cliente in range(self.numero_clientes)
        ]
        for primeiro_cliente, segundo_cliente in self.pares_conflitantes:
            conflitos_por_cliente[primeiro_cliente].add(segundo_cliente)
            conflitos_por_cliente[segundo_cliente].add(primeiro_cliente)
        self.conflitos = tuple(frozenset(grupo) for grupo in conflitos_por_cliente)
        self.indices_conflitos = tuple(
            np.array(sorted(grupo), dtype=int) for grupo in conflitos_por_cliente
        )

    @property
    def numero_facilidades(self) -> int:
        """Number of facilities.

        Returns
        -------
        int
            Length of the capacity vector.
        """
        return len(self.capacidades)

    @property
    def numero_clientes(self) -> int:
        """Number of customers.

        Returns
        -------
        int
            Length of the demand vector.
        """
        return len(self.demandas)


def _validar_instancia(instancia: Instancia) -> None:
    """Check sizes, signs, total capacity and conflicting pairs of an instance.

    Parameters
    ----------
    instancia : Instancia
        Instance whose arrays were already converted to integers.

    Raises
    ------
    ValueError
        On the first inconsistency found.
    """
    numero_facilidades = len(instancia.capacidades)
    numero_clientes = len(instancia.demandas)
    if numero_facilidades == 0 or numero_clientes == 0:
        raise ValueError("A instância precisa de facilidades e de clientes.")
    if len(instancia.custos_fixos) != numero_facilidades:
        raise ValueError("Há um custo fixo por facilidade.")
    if instancia.custos_transporte.shape != (numero_clientes, numero_facilidades):
        raise ValueError("CustosTransporte deve ter uma linha por cliente.")
    for nome, valores in (
        ("Capacidades", instancia.capacidades),
        ("CustosFixos", instancia.custos_fixos),
        ("Demandas", instancia.demandas),
        ("CustosTransporte", instancia.custos_transporte),
    ):
        if np.any(valores < 0):
            raise ValueError(f"{nome} não pode ter valores negativos.")
    if instancia.capacidades.sum() < instancia.demandas.sum():
        raise ValueError("A capacidade total é menor que a demanda total.")
    for primeiro_cliente, segundo_cliente in instancia.pares_conflitantes:
        dentro_do_intervalo = (
            0 <= primeiro_cliente < numero_clientes
            and 0 <= segundo_cliente < numero_clientes
        )
        if not dentro_do_intervalo or primeiro_cliente == segundo_cliente:
            raise ValueError(
                f"Par conflitante inválido: ({primeiro_cliente}, {segundo_cliente})."
            )


def ler_instancia(caminho: str | Path) -> Instancia:
    """Read an instance file in the format of the course.

    The file declares ``Facilidades``, ``Clientes``, ``Capacidades``,
    ``CustosFixos``, ``Demandas``, ``CustosTransporte``, ``Conflitos`` and
    ``ParesConflitantes``. Customers in the conflicting pairs start at one.

    Parameters
    ----------
    caminho : str | Path
        Path of the instance file.

    Returns
    -------
    Instancia
        The instance, with conflicting pairs indexed from zero.

    Raises
    ------
    ValueError
        If a field is missing or its size disagrees with the declared counts.
    """
    texto = Path(caminho).read_text(encoding="utf-8-sig")
    numero_facilidades = _extrair_inteiro(texto, "Facilidades")
    numero_clientes = _extrair_inteiro(texto, "Clientes")
    numero_conflitos = _extrair_inteiro(texto, "Conflitos")
    capacidades = _extrair_vetor(texto, "Capacidades")
    demandas = _extrair_vetor(texto, "Demandas")
    pares = _extrair_matriz(texto, "ParesConflitantes", permitir_vazia=True)

    if len(capacidades) != numero_facilidades:
        raise ValueError("Capacidades não tem uma entrada por facilidade.")
    if len(demandas) != numero_clientes:
        raise ValueError("Demandas não tem uma entrada por cliente.")
    if len(pares) != numero_conflitos:
        raise ValueError("ParesConflitantes não tem o número declarado de pares.")
    if any(len(par) != 2 for par in pares):
        raise ValueError("Cada par conflitante deve ter exatamente dois clientes.")

    return Instancia(
        capacidades=np.array(capacidades, dtype=int),
        custos_fixos=np.array(_extrair_vetor(texto, "CustosFixos"), dtype=int),
        demandas=np.array(demandas, dtype=int),
        custos_transporte=np.array(
            _extrair_matriz(texto, "CustosTransporte"), dtype=int
        ),
        pares_conflitantes=tuple(
            (primeiro_cliente - 1, segundo_cliente - 1)
            for primeiro_cliente, segundo_cliente in pares
        ),
    )


def _extrair_inteiro(texto: str, nome: str) -> int:
    """Read a scalar field such as ``Facilidades = 4;``.

    Parameters
    ----------
    texto : str
        Contents of the instance file.
    nome : str
        Name of the field.

    Returns
    -------
    int
        Value of the field.

    Raises
    ------
    ValueError
        If the field is missing.
    """
    encontrado = re.search(rf"\b{nome}\s*=\s*(-?\d+)\s*;", texto)
    if encontrado is None:
        raise ValueError(f"Campo '{nome}' não encontrado.")
    return int(encontrado.group(1))


def _extrair_vetor(texto: str, nome: str) -> list[int]:
    """Read a vector field such as ``Demandas = [3, 5, 2];``.

    Parameters
    ----------
    texto : str
        Contents of the instance file.
    nome : str
        Name of the field.

    Returns
    -------
    list[int]
        Values of the vector, possibly empty.

    Raises
    ------
    ValueError
        If the field is missing.
    """
    encontrado = re.search(rf"\b{nome}\s*=\s*\[(.*?)\]\s*;", texto, re.DOTALL)
    if encontrado is None:
        raise ValueError(f"Vetor '{nome}' não encontrado.")
    conteudo = encontrado.group(1).strip()
    if not conteudo:
        return []
    return [int(valor) for valor in conteudo.split(",")]


def _extrair_matriz(
    texto: str, nome: str, permitir_vazia: bool = False
) -> list[list[int]]:
    """Read a matrix field such as ``CustosTransporte = [| 1, 2 | 3, 4 |];``.

    Parameters
    ----------
    texto : str
        Contents of the instance file.
    nome : str
        Name of the field.
    permitir_vazia : bool, optional
        Whether the empty form ``Nome = [];`` is accepted. Default is False.

    Returns
    -------
    list[list[int]]
        One list per row.

    Raises
    ------
    ValueError
        If the field is missing.
    """
    encontrado = re.search(rf"\b{nome}\s*=\s*\[\|(.*?)\|\]\s*;", texto, re.DOTALL)
    if encontrado is None:
        vazia = re.search(rf"\b{nome}\s*=\s*\[\s*\]\s*;", texto)
        if permitir_vazia and vazia is not None:
            return []
        raise ValueError(f"Matriz '{nome}' não encontrada.")
    linhas = [linha for linha in encontrado.group(1).split("|") if linha.strip()]
    return [
        [int(valor) for valor in linha.split(",") if valor.strip()]
        for linha in linhas
    ]


# ---------------------------------------------------------------------------
# Solution
# ---------------------------------------------------------------------------


def facilidades_usadas(alocacao: Alocacao) -> VetorInteiro:
    """Mark the facilities that send something to at least one customer.

    Parameters
    ----------
    alocacao : Alocacao
        Allocation matrix.

    Returns
    -------
    VetorInteiro
        One for each facility with positive load, zero otherwise.
    """
    return (alocacao.sum(axis=0) > 0).astype(int)


def custo_solucao(
    instancia: Instancia, alocacao: Alocacao, abertas: VetorInteiro
) -> int:
    """Total cost of a solution, fixed costs plus transport costs.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    alocacao : Alocacao
        Allocation matrix.
    abertas : VetorInteiro
        Binary vector of open facilities.

    Returns
    -------
    int
        Fixed cost of the open facilities plus the cost of every shipment.
    """
    custo_fixo = int(instancia.custos_fixos @ abertas)
    custo_transporte = int(np.sum(instancia.custos_transporte * alocacao))
    return custo_fixo + custo_transporte


def erros_da_solucao(
    instancia: Instancia, alocacao: Alocacao, abertas: VetorInteiro
) -> list[str]:
    """List every constraint a solution violates.

    Parameters
    ----------
    instancia : Instancia
        Problem data.
    alocacao : Alocacao
        Allocation matrix.
    abertas : VetorInteiro
        Binary vector of open facilities.

    Returns
    -------
    list[str]
        One message per violation; empty when the solution is feasible.
    """
    formato_esperado = (instancia.numero_clientes, instancia.numero_facilidades)
    if alocacao.shape != formato_esperado:
        return [
            f"A alocação tem formato {alocacao.shape}, e não {formato_esperado}."
        ]
    if abertas.shape != (instancia.numero_facilidades,):
        return ["O vetor de facilidades abertas tem o tamanho errado."]

    erros: list[str] = []
    if np.any(alocacao < 0):
        erros.append("A alocação tem quantidades negativas.")
    if np.any((abertas != 0) & (abertas != 1)):
        erros.append("O vetor de facilidades abertas não é binário.")

    recebido = alocacao.sum(axis=1)
    for cliente in np.flatnonzero(recebido != instancia.demandas):
        erros.append(
            f"O cliente {cliente + 1} recebe {recebido[cliente]}, "
            f"mas demanda {instancia.demandas[cliente]}."
        )
    cargas = alocacao.sum(axis=0)
    capacidade_aberta = instancia.capacidades * abertas
    for facilidade in np.flatnonzero(cargas > capacidade_aberta):
        erros.append(
            f"A facilidade {facilidade + 1} envia {cargas[facilidade]}, "
            f"mas oferece {capacidade_aberta[facilidade]}."
        )
    for primeiro_cliente, segundo_cliente in instancia.pares_conflitantes:
        compartilhadas = (alocacao[primeiro_cliente] > 0) & (
            alocacao[segundo_cliente] > 0
        )
        for facilidade in np.flatnonzero(compartilhadas):
            erros.append(
                f"Os clientes {primeiro_cliente + 1} e {segundo_cliente + 1}, "
                f"em conflito, dividem a facilidade {facilidade + 1}."
            )
    return erros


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
# Greedy construction
# ---------------------------------------------------------------------------


def construir_alocacao(
    instancia: Instancia,
    disponiveis: VetorInteiro,
    ordem_clientes: Iterable[int],
    escolher_facilidade: EscolhaFacilidade,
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
            facilidade = escolher_facilidade(cliente, candidatas, residual)
            quantidade = min(demanda_restante, int(residual[facilidade]))
            alocacao[cliente, facilidade] += quantidade
            residual[facilidade] -= quantidade
            demanda_restante -= quantidade
            bloqueadas[instancia.indices_conflitos[cliente], facilidade] = True
    return alocacao


def escolher_da_lista_restrita(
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
    capacidades = instancia.capacidades[candidatas]
    primeiro_uso = residual[candidatas] == capacidades
    notas = (
        instancia.custos_transporte[cliente, candidatas]
        + instancia.custos_fixos[candidatas] * primeiro_uso / capacidades
    )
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
        escolher_da_lista_restrita,
        instancia=instancia,
        alpha=ALPHA_CONSTRUCAO,
        gerador_aleatorio=gerador_aleatorio,
    )
    return construir_alocacao(instancia, disponiveis, ordem_clientes, escolher)


# ---------------------------------------------------------------------------
# Matrix neighbourhood: transfer, swap, close or replace
# ---------------------------------------------------------------------------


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


def propor_fechamento_ou_troca(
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


def vizinho_matricial(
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
        reparo = propor_fechamento_ou_troca(
            instancia, alocacao, abertas, gerador_aleatorio
        )
        if reparo is not None:
            return reparo.alocacao, reparo.abertas

    vizinho = _propor_transferencia_ou_troca(instancia, alocacao, gerador_aleatorio)
    if vizinho is not None:
        return vizinho
    if not tentou_fechamento:
        reparo = propor_fechamento_ou_troca(
            instancia, alocacao, abertas, gerador_aleatorio
        )
        if reparo is not None:
            return reparo.alocacao, reparo.abertas
    return None


# ---------------------------------------------------------------------------
# Graphs: conflict graph, links and min-cost flow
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


def resolver_rede_transporte(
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


def construir_ligacoes_grasp(
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    disponiveis: VetorInteiro,
    clientes_com_demanda: list[int],
    gerador_aleatorio: random.Random,
) -> Ligacoes | None:
    """GRASP construction of the links of each facility.

    The links start as the customers served in a GRASP construction. Then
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


def _reparar_ligacoes(
    grafo_conflitos: nx.Graph, ligacoes: Ligacoes, reparo: Reparo
) -> Ligacoes:
    """Update the links after a facility is closed or replaced.

    The closed facility loses all links. Each facility that received load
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


def vizinho_ligacoes(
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
        reparo = propor_fechamento_ou_troca(
            instancia, alocacao, abertas, gerador_aleatorio
        )
        if reparo is not None:
            return _reparar_ligacoes(grafo_conflitos, ligacoes, reparo)
    return _propor_ligacoes(
        instancia, grafo_conflitos, ligacoes, clientes_com_demanda, gerador_aleatorio
    )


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
    ligacoes = construir_ligacoes_grasp(
        instancia,
        grafo_conflitos,
        disponiveis,
        clientes_com_demanda,
        gerador_aleatorio,
    )
    if ligacoes is None:
        return None
    solucao = resolver_rede_transporte(instancia, grafo_conflitos, ligacoes)
    if solucao is None:
        return None
    return SolucaoLigacoes(ligacoes, *solucao)


def busca_local_ligacoes(
    instancia: Instancia,
    grafo_conflitos: nx.Graph,
    solucao: SolucaoLigacoes,
    clientes_com_demanda: list[int],
    passos: int,
    gerador_aleatorio: random.Random,
    registro: "RegistroRodada",
) -> SolucaoLigacoes:
    """Draw link neighbours and accept only improvements.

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

    Returns
    -------
    SolucaoLigacoes
        Best solution reached by the local search.

    Raises
    ------
    FimDaRodada
        When a feasible evaluation reaches the deadline.
    """
    ligacoes = solucao.ligacoes
    alocacao, abertas, custo_atual = solucao.alocacao, solucao.abertas, solucao.custo
    for _passo in range(passos):
        if not clientes_com_demanda:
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
        if novas_ligacoes is None:
            continue
        vizinho = resolver_rede_transporte(
            instancia, grafo_conflitos, novas_ligacoes
        )
        if vizinho is None:
            continue
        alocacao_vizinha, abertas_vizinhas, custo_vizinho = vizinho
        registro.registrar(custo_vizinho, alocacao_vizinha, abertas_vizinhas)
        if custo_vizinho < custo_atual:
            ligacoes = novas_ligacoes
            alocacao, abertas = alocacao_vizinha, abertas_vizinhas
            custo_atual = custo_vizinho
    return SolucaoLigacoes(ligacoes, alocacao, abertas, custo_atual)


# ---------------------------------------------------------------------------
# Simulated annealing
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
# Path relinking
# ---------------------------------------------------------------------------


E = TypeVar("E")
M = TypeVar("M")

DISTANCIA_MINIMA_GUIA = 2
"""Smallest distance at which a guide can have an intermediate solution."""


@dataclass(eq=False)
class SolucaoElite(Generic[E]):
    """A search state and its known cost.

    Attributes
    ----------
    estado : E
        State used by the search representation.
    custo : int
        Total cost of the solution.
    """

    estado: E
    custo: int


def reconectar(
    ponta_a: SolucaoElite[E],
    ponta_b: SolucaoElite[E],
    diferencas: Callable[[E, E], list[M]],
    aplicar: Callable[[E, E, M], E],
    avaliar: Callable[[E], int | None],
    maximo_passos: int,
    amostra: int,
    gerador_aleatorio: random.Random,
) -> SolucaoElite[E] | None:
    """Walk from both ends alternately and keep the best intermediate solution.

    The cheaper end moves first. Each step takes the best feasible sampled
    move, even if it raises the cost. If all sampled intermediate states are
    infeasible, the first one becomes the next position on the path. The
    original endpoints have known costs and are excluded from evaluation.

    Parameters
    ----------
    ponta_a, ponta_b : SolucaoElite[E]
        Endpoints of the path.
    diferencas : callable
        Generate moves from the current state towards the target state.
    aplicar : callable
        Given the current state, target and move, return a new state that
        agrees with the target on more attributes and preserves their matches.
    avaliar : callable
        Record the evaluated state and return its cost, or None if infeasible.
    maximo_passos : int
        Maximum number of steps along the path.
    amostra : int
        Maximum number of moves to draw at each step.
    gerador_aleatorio : random.Random
        Random number generator for sampling moves.

    Returns
    -------
    SolucaoElite[E] | None
        Cheapest feasible state evaluated along the path, if one was found.
    """
    melhor, pior = sorted((ponta_a, ponta_b), key=lambda ponta: ponta.custo)
    frentes = [melhor.estado, pior.estado]
    lado = 0
    caminho = None
    for _ in range(maximo_passos):
        movel, alvo = frentes[lado], frentes[1 - lado]
        movimentos = diferencas(movel, alvo)
        sorteados = gerador_aleatorio.sample(
            movimentos, min(amostra, len(movimentos))
        )
        vizinhas = (aplicar(movel, alvo, movimento) for movimento in sorteados)
        opcoes = [vizinha for vizinha in vizinhas if vizinha != alvo]
        if not opcoes:
            break

        melhor_opcao = None
        for vizinha in opcoes:
            custo = avaliar(vizinha)
            if custo is not None and (
                melhor_opcao is None or custo < melhor_opcao.custo
            ):
                melhor_opcao = SolucaoElite(vizinha, custo)
        frentes[lado] = (
            melhor_opcao.estado if melhor_opcao is not None else opcoes[0]
        )
        if melhor_opcao is not None and (
            caminho is None or melhor_opcao.custo < caminho.custo
        ):
            caminho = melhor_opcao
        lado = 1 - lado
    return caminho


def atualizar_elite(
    elite: list[SolucaoElite[E]],
    candidata: SolucaoElite[E],
    distancia: Callable[[E, E], int],
    tamanho: int,
    diferenca_minima: int,
) -> bool:
    """Offer a distinct solution to the elite pool, changing it in place.

    A full pool accepts a candidate that beats its best solution, or one
    that beats its worst and meets the distance threshold for every member.
    Among the members that cost more than the candidate, the closest one
    leaves. Ties are broken in favour of removing the more expensive one.

    Parameters
    ----------
    elite : list of SolucaoElite[E]
        Current pool.
    candidata : SolucaoElite[E]
        Solution offered to the pool.
    distancia : callable
        Number of differing attributes between two states.
    tamanho : int
        Positive capacity of the pool.
    diferenca_minima : int
        Minimum distance required for a candidate that does not beat the best.

    Returns
    -------
    bool
        Whether the candidate entered the pool.
    """
    distancias = [distancia(candidata.estado, outra.estado) for outra in elite]
    if 0 in distancias:
        return False
    if len(elite) < tamanho:
        elite.append(candidata)
        return True

    supera_melhor = candidata.custo < min(outra.custo for outra in elite)
    diferente = (
        candidata.custo < max(outra.custo for outra in elite)
        and min(distancias) >= diferenca_minima
    )
    if not (supera_melhor or diferente):
        return False

    mais_caras = (
        indice for indice, outra in enumerate(elite) if outra.custo > candidata.custo
    )
    sai = min(
        mais_caras, key=lambda indice: (distancias[indice], -elite[indice].custo)
    )
    elite[sai] = candidata
    return True


def sortear_guia(
    elite: list[SolucaoElite[E]],
    estado: E,
    distancia: Callable[[E, E], int],
    gerador_aleatorio: random.Random,
) -> SolucaoElite[E] | None:
    """Draw an elite guide with probability proportional to its distance.

    Parameters
    ----------
    elite : list of SolucaoElite[E]
        Current pool.
    estado : E
        State to be relinked with the guide.
    distancia : callable
        Number of differing attributes between two states.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    SolucaoElite[E] | None
        Guide that differs on at least two attributes, if available.
    """
    candidatas = [
        (outra, diferenca)
        for outra in elite
        if (diferenca := distancia(estado, outra.estado)) >= DISTANCIA_MINIMA_GUIA
    ]
    if not candidatas:
        return None
    solucoes, pesos = zip(*candidatas)
    return gerador_aleatorio.choices(solucoes, weights=pesos)[0]


# ---------------------------------------------------------------------------
# Run control
# ---------------------------------------------------------------------------


class FimDaRodada(Exception):
    """Raised when the time budget of a run is over."""


@dataclass(eq=False)
class ResultadoRodada:
    """Summary of one run of a method.

    Attributes
    ----------
    melhor_custo : int | None
        Cost of the best solution, or None if no solution was found.
    melhor_custo_inicial : int | None
        Best cost among the constructed solutions (BIni).
    melhor_alocacao : Alocacao | None
        Allocation of the best solution.
    melhores_abertas : VetorInteiro | None
        Open facilities of the best solution.
    avaliacoes : int
        Number of evaluated solutions.
    segundos : float
        Elapsed time, in seconds.
    """

    melhor_custo: int | None
    melhor_custo_inicial: int | None
    melhor_alocacao: Alocacao | None
    melhores_abertas: VetorInteiro | None
    avaliacoes: int
    segundos: float


class RegistroRodada:
    """Keep the best solutions of a run and enforce its time limit.

    The limit is cooperative: every evaluation, and every call to
    ``verificar_prazo``, raises ``FimDaRodada`` once the deadline has passed.
    An evaluation that arrives after the deadline is discarded.

    Parameters
    ----------
    limite_segundos : float
        Time budget of the run, in seconds.
    """

    def __init__(self, limite_segundos: float) -> None:
        """Start the clock and clear the best values."""
        self.inicio = perf_counter()
        self.prazo = self.inicio + limite_segundos
        self.melhor_custo: int | None = None
        self.melhor_custo_inicial: int | None = None
        self.melhor_alocacao: Alocacao | None = None
        self.melhores_abertas: VetorInteiro | None = None
        self.avaliacoes = 0

    def fracao_consumida(self) -> float:
        """Fraction of the time budget already used.

        Returns
        -------
        float
            Zero at the start, one or more at the deadline.
        """
        return (perf_counter() - self.inicio) / (self.prazo - self.inicio)

    def verificar_prazo(self) -> None:
        """Stop the run if the deadline has passed.

        Raises
        ------
        FimDaRodada
            When the time budget is over.
        """
        if perf_counter() >= self.prazo:
            raise FimDaRodada

    def registrar(
        self,
        custo: int,
        alocacao: Alocacao,
        abertas: VetorInteiro,
        *,
        inicial: bool = False,
    ) -> int:
        """Record an evaluated solution whose cost is already known.

        Parameters
        ----------
        custo : int
            Total cost of the solution.
        alocacao : Alocacao
            Allocation of the solution.
        abertas : VetorInteiro
            Open facilities of the solution.
        inicial : bool, optional
            Whether the solution comes from a construction. Default is False.

        Returns
        -------
        int
            The same cost, for convenience.

        Raises
        ------
        FimDaRodada
            When the time budget is over; the solution is then discarded.
        """
        self.verificar_prazo()
        self.avaliacoes += 1
        if inicial and (
            self.melhor_custo_inicial is None or custo < self.melhor_custo_inicial
        ):
            self.melhor_custo_inicial = custo
        if self.melhor_custo is None or custo < self.melhor_custo:
            self.melhor_custo = custo
            self.melhor_alocacao = alocacao.copy()
            self.melhores_abertas = abertas.copy()
        return custo

    def avaliar(
        self,
        instancia: Instancia,
        alocacao: Alocacao,
        abertas: VetorInteiro,
        *,
        inicial: bool = False,
    ) -> int:
        """Compute the cost of a solution and record it.

        Parameters
        ----------
        instancia : Instancia
            Problem data.
        alocacao : Alocacao
            Allocation of the solution.
        abertas : VetorInteiro
            Open facilities of the solution.
        inicial : bool, optional
            Whether the solution comes from a construction. Default is False.

        Returns
        -------
        int
            Total cost of the solution.

        Raises
        ------
        FimDaRodada
            When the time budget is over.
        """
        custo = custo_solucao(instancia, alocacao, abertas)
        return self.registrar(custo, alocacao, abertas, inicial=inicial)


Busca = Callable[[Instancia, int, RegistroRodada], None]
"""Search loop of a method: runs until ``FimDaRodada`` is raised."""


def executar_rodada(
    busca: Busca, instancia: Instancia, semente: int, limite_segundos: float
) -> ResultadoRodada:
    """Run a search loop with a seed and a time limit.

    Parameters
    ----------
    busca : Busca
        Search loop of the method.
    instancia : Instancia
        Problem data.
    semente : int
        Seed of the random number generator.
    limite_segundos : float
        Time budget, in seconds.

    Returns
    -------
    ResultadoRodada
        Best costs, best solution, number of evaluations and elapsed time.

    Raises
    ------
    ValueError
        If the time limit is not positive.
    """
    if limite_segundos <= 0:
        raise ValueError("O limite de tempo deve ser positivo.")
    registro = RegistroRodada(limite_segundos)
    try:
        busca(instancia, semente, registro)
    except FimDaRodada:
        pass
    return ResultadoRodada(
        melhor_custo=registro.melhor_custo,
        melhor_custo_inicial=registro.melhor_custo_inicial,
        melhor_alocacao=registro.melhor_alocacao,
        melhores_abertas=registro.melhores_abertas,
        avaliacoes=registro.avaliacoes,
        segundos=perf_counter() - registro.inicio,
    )

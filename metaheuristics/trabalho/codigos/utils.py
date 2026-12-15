"""Problem definition and run protocol for the CFLP with conflicting customers.

Article: Section 3 (sec:definicao_problema), "Definição do Problema",
and Section 8.1 (subsec:protocolo), "Instâncias e Protocolo".

Each customer receives its full demand, possibly from several facilities.
An open facility pays a fixed cost and serves at most its capacity.
Customers in conflict cannot share a facility. A solution consists of an
allocation matrix and a binary vector of open facilities. See
``construtiva``, ``grasp``, ``grasp_grafos`` and ``ga`` for the methods.

Correspondence with the article
-------------------------------
- ``VetorInteiro``, ``Alocacao`` and ``Instancia`` represent the instance.
  The instance stores d_i, C_j, f_j, c_ij and P as ``demandas``, ``capacidades``,
  ``custos_fixos``, ``custos_transporte`` and ``pares_conflitantes``.
  ``ler_instancia``, ``_validar_instancia`` and the ``_extrair_*`` helpers
  read and validate the data.
- ``facilidades_usadas`` sets y_j as in the last line of each
  construction function (Algorithms 1, 2 and 4). ``custo_solucao``
  computes the objective and ``erros_da_solucao`` checks the four
  feasibility conditions.
- ``FimDaRodada``, ``ResultadoRodada``, ``RegistroRodada``,
  ``Busca`` and ``executar_rodada`` implement seeded, time-limited runs.
  BIni and Best are recorded as ``melhor_custo_inicial`` and
  ``melhor_custo``, respectively, as in Section 8.3.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from dataclasses import field
from pathlib import Path
from time import perf_counter

import numpy as np
from numpy.typing import NDArray

VetorInteiro = NDArray[np.int_]
"""One-dimensional integer array (capacities, demands, open facilities...)."""

Alocacao = NDArray[np.int_]
"""Integer matrix with one row per customer and one column per facility."""


# ---------------------------------------------------------------------------
# Instance (Section 3)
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
# Solution (Section 3)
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


# ---------------------------------------------------------------------------
# Run protocol (Section 8.1)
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

    def verificar_tempo_limite(self) -> None:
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
        self.verificar_tempo_limite()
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

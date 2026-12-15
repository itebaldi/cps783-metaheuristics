"""Mixed path relinking shared by ``grasp_pr_grafos`` and ``ga_pr``.

Final article: Section 7, "Path-Relinking", and Algorithm 4 (Appendix A).

The elite pool keeps distinct states. A guide is drawn with probability
proportional to its distance from the current state. The search alternates
between the two ends of the path and keeps the best feasible intermediate.

Correspondence with the article
-------------------------------
- ``SolucaoElite`` stores a state and its cost. ``atualizar_elite`` maintains
  the quality and diversity of the "lista elite".
- ``sortear_guia`` draws the "solução guia" with a minimum distance of
  ``DISTANCIA_MINIMA_GUIA`` (2).
- ``reconectar`` implements Algorithm 4. The two methods pass the limits of
  20 steps per path and eight sampled moves per step.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic
from typing import TypeVar

Estado = TypeVar("Estado")
Movimento = TypeVar("Movimento")

DISTANCIA_MINIMA_GUIA = 2
"""Smallest distance at which a guide can have an intermediate solution."""


@dataclass(eq=False)
class SolucaoElite(Generic[Estado]):
    """A search state and its known cost.

    Attributes
    ----------
    estado : Estado
        State used by the search representation.
    custo : int
        Total cost of the solution.
    """

    estado: Estado
    custo: int


# ---------------------------------------------------------------------------
# Elite pool (Section 7)
# ---------------------------------------------------------------------------


def atualizar_elite(
    elite: list[SolucaoElite[Estado]],
    candidata: SolucaoElite[Estado],
    distancia: Callable[[Estado, Estado], int],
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
    elite : list of SolucaoElite[Estado]
        Current pool.
    candidata : SolucaoElite[Estado]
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


# ---------------------------------------------------------------------------
# Guide selection (Section 7)
# ---------------------------------------------------------------------------


def sortear_guia(
    elite: list[SolucaoElite[Estado]],
    estado: Estado,
    distancia: Callable[[Estado, Estado], int],
    gerador_aleatorio: random.Random,
) -> SolucaoElite[Estado] | None:
    """Draw an elite guide with probability proportional to its distance.

    Parameters
    ----------
    elite : list of SolucaoElite[Estado]
        Current pool.
    estado : Estado
        State to be relinked with the guide.
    distancia : callable
        Number of differing attributes between two states.
    gerador_aleatorio : random.Random
        Random number generator.

    Returns
    -------
    SolucaoElite[Estado] | None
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
# Mixed path relinking (Section 7, Algorithm 4)
# ---------------------------------------------------------------------------


def reconectar(
    ponta_a: SolucaoElite[Estado],
    ponta_b: SolucaoElite[Estado],
    diferencas: Callable[[Estado, Estado], list[Movimento]],
    aplicar: Callable[[Estado, Estado, Movimento], Estado],
    avaliar: Callable[[Estado], int | None],
    maximo_passos: int,
    amostra: int,
    gerador_aleatorio: random.Random,
) -> SolucaoElite[Estado] | None:
    """Walk from both ends alternately and keep the best intermediate solution.

    The cheaper end moves first. Each step takes the best feasible sampled
    move, even if it raises the cost. If all sampled intermediate states are
    infeasible, the first one becomes the next position on the path. The
    original endpoints have known costs and are excluded from evaluation.

    Parameters
    ----------
    ponta_a, ponta_b : SolucaoElite[Estado]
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
    SolucaoElite[Estado] | None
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

import random
from itertools import combinations

import numpy as np
import pytest

from metaheuristics.trabalho.codigos.grasp_grafos import Ligacoes
from metaheuristics.trabalho.codigos.grasp_grafos import construir_solucao_ligacoes
from metaheuristics.trabalho.codigos.grasp_grafos import criar_grafo_conflitos
from metaheuristics.trabalho.codigos.grasp_grafos import fluxo_minimo
from metaheuristics.trabalho.codigos.grasp_pr_grafos import aplicar_ligacao
from metaheuristics.trabalho.codigos.grasp_pr_grafos import diferencas_ligacoes
from metaheuristics.trabalho.codigos.grasp_pr_grafos import distancia_ligacoes
from metaheuristics.trabalho.codigos.grasp_pr_grafos import executar_grasp_pr_grafos
from metaheuristics.trabalho.codigos.path_relinking import SolucaoElite
from metaheuristics.trabalho.codigos.path_relinking import reconectar
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import custo_solucao
from metaheuristics.trabalho.codigos.utils import erros_da_solucao

OTIMO_TOY = 7932


def test_grasp_pr_grafos__toy_retorna_solucao_viavel(
    instancia_toy: Instancia,
) -> None:
    resultado = executar_grasp_pr_grafos(
        instancia_toy, semente=42, limite_segundos=0.5
    )

    assert resultado.melhor_alocacao is not None
    assert resultado.melhores_abertas is not None
    alocacao, abertas = resultado.melhor_alocacao, resultado.melhores_abertas
    assert erros_da_solucao(instancia_toy, alocacao, abertas) == []
    assert custo_solucao(instancia_toy, alocacao, abertas) == resultado.melhor_custo
    assert resultado.melhor_custo_inicial is not None
    assert OTIMO_TOY <= resultado.melhor_custo <= resultado.melhor_custo_inicial


def test_aplicar_ligacao__copia_so_a_facilidade_escolhida() -> None:
    corrente = (frozenset({0}), frozenset({1}), frozenset({0, 2}))
    alvo = (frozenset({1}), frozenset({2}), frozenset({1, 2}))

    resultado = aplicar_ligacao(corrente, alvo, 1)

    assert resultado == (corrente[0], alvo[1], corrente[2])
    assert diferencas_ligacoes(resultado, alvo) == [0, 2]
    assert (
        distancia_ligacoes(resultado, alvo) == distancia_ligacoes(corrente, alvo) - 1
    )


def test_reconectar_ligacoes__toy_sem_conflito(instancia_toy: Instancia) -> None:
    grafo = criar_grafo_conflitos(instancia_toy)
    disponiveis = np.ones(instancia_toy.numero_facilidades, dtype=int)
    clientes = np.flatnonzero(instancia_toy.demandas).tolist()
    pontas: list[SolucaoElite[Ligacoes]] = []
    for semente in range(50):
        solucao = construir_solucao_ligacoes(
            instancia_toy, grafo, disponiveis, clientes, random.Random(semente)
        )
        if solucao is not None:
            pontas.append(SolucaoElite(solucao.ligacoes, solucao.custo))

    par = next(
        (
            (ponta_a, ponta_b)
            for ponta_a, ponta_b in combinations(pontas, 2)
            if distancia_ligacoes(ponta_a.estado, ponta_b.estado) >= 2
        ),
        None,
    )
    if par is None:
        pytest.skip(
            "O toy não gerou dois estados de ligações com distância suficiente."
        )

    avaliadas: list[Ligacoes] = []

    def avaliar(ligacoes: Ligacoes) -> int | None:
        avaliadas.append(ligacoes)
        solucao = fluxo_minimo(instancia_toy, grafo, ligacoes)
        if solucao is None:
            return None
        alocacao, abertas, custo = solucao
        assert erros_da_solucao(instancia_toy, alocacao, abertas) == []
        return custo

    ponta_a, ponta_b = par
    religada = reconectar(
        ponta_a,
        ponta_b,
        diferencas_ligacoes,
        aplicar_ligacao,
        avaliar,
        20,
        8,
        random.Random(42),
    )

    assert avaliadas
    if religada is not None:
        assert avaliar(religada.estado) == religada.custo

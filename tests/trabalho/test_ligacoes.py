import random
from pathlib import Path

import numpy as np
import pytest

PASTA = Path(__file__).parent
I_50 = PASTA.parents[1] / "metaheuristics" / "trabalho" / "inputs" / "I_50.txt"


def _ligacoes_por_lista(
    notebook, instance, conflitos, disponiveis, clientes, alpha, gerador
):
    """Versão original da expansão, que monta a lista inteira de candidatos a cada
    sorteio. Serve de referência para a versão vetorizada do notebook."""
    ordem_clientes = list(clientes)
    gerador.shuffle(ordem_clientes)
    alocacao = notebook["tentativa_alocacao_gulosa"](
        instance, disponiveis, ordem_clientes, gerador, alpha=alpha
    )
    if alocacao is None:
        return None
    ligacoes = [
        set(np.flatnonzero(alocacao[:, facilidade]).tolist())
        for facilidade in range(instance.n_facilidades)
    ]
    while True:
        candidatos = [
            (
                int(instance.custos_transporte[cliente, facilidade]),
                facilidade,
                cliente,
            )
            for facilidade, atendidos in enumerate(ligacoes)
            if atendidos
            for cliente in clientes
            if cliente not in atendidos and atendidos.isdisjoint(conflitos[cliente])
        ]
        if not candidatos:
            return tuple(frozenset(atendidos) for atendidos in ligacoes)
        menor = min(custo for custo, _, _ in candidatos)
        maior = max(custo for custo, _, _ in candidatos)
        limite = menor + alpha * (maior - menor)
        _, facilidade, cliente = gerador.choice(
            [arco for arco in candidatos if arco[0] <= limite]
        )
        ligacoes[facilidade].add(cliente)


@pytest.fixture(scope="module", params=["toy", "I_50"])
def cenario(request, notebook):
    caminho = PASTA / "toy.txt" if request.param == "toy" else I_50
    instance = notebook["load_instance_from_txt"](caminho)
    conflitos = notebook["criar_grafo_conflitos"](instance)
    clientes = np.flatnonzero(instance.demandas).tolist()
    disponiveis = np.ones(instance.n_facilidades, dtype=int)
    return instance, conflitos, disponiveis, clientes


@pytest.mark.parametrize("seed", range(5))
def test_expansao_vetorizada_repete_a_original(notebook, cenario, seed):
    instance, conflitos, disponiveis, clientes = cenario

    esperado = _ligacoes_por_lista(
        notebook,
        instance,
        conflitos,
        disponiveis,
        clientes,
        0.35,
        random.Random(seed),
    )
    obtido = notebook["construir_ligacoes_grasp"](
        instance, conflitos, disponiveis, clientes, 0.35, random.Random(seed)
    )

    assert obtido == esperado


def _primeira_construcao(notebook, cenario, cronometro=None):
    """Ligações da primeira semente em que a alocação gulosa não falha."""
    instance, conflitos, disponiveis, clientes = cenario
    for seed in range(50):
        ligacoes = notebook["construir_ligacoes_grasp"](
            instance,
            conflitos,
            disponiveis,
            clientes,
            0.35,
            random.Random(seed),
            cronometro,
        )
        if ligacoes is not None:
            return ligacoes
    raise AssertionError("Nenhuma construção completa em 50 sementes")


def test_ligacoes_sao_independentes_e_maximais(notebook, cenario):
    _, conflitos, _, clientes = cenario

    ligacoes = _primeira_construcao(notebook, cenario)

    for atendidos in ligacoes:
        assert not any(
            conflitos.has_edge(a, b) for a in atendidos for b in atendidos
        )
        if atendidos:
            # Nenhum cliente compatível ficou de fora de uma facilidade usada
            assert all(
                cliente in atendidos or not atendidos.isdisjoint(conflitos[cliente])
                for cliente in clientes
            )


def test_expansao_para_quando_o_tempo_acaba(notebook, cenario):
    instance, conflitos, _, _ = cenario
    cronometro = notebook["Cronometro"](1e-9)
    cronometro.iniciar()

    ligacoes = _primeira_construcao(notebook, cenario, cronometro)

    # Sem expansão, só as ligações da alocação gulosa, que já atendem a demanda
    assert (
        notebook["resolver_rede_transporte"](instance, conflitos, ligacoes)
        is not None
    )

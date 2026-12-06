import random
from pathlib import Path

import pytest

I_50 = (
    Path(__file__).parents[2] / "metaheuristics" / "trabalho" / "inputs" / "I_50.txt"
)


def test_rcl_com_alpha_zero_escolhe_a_menor_pontuacao(notebook):
    # A abertura entra como custo fixo / capacidade, só nas facilidades sem uso
    instance = notebook["load_instance_from_txt"](I_50)
    candidatas = list(range(instance.n_facilidades))
    livre = instance.capacidades.copy()
    livre[0] -= 1
    abertura = instance.custos_fixos / instance.capacidades
    abertura[0] = 0

    for cliente in range(instance.n_clientes):
        pontuacao = instance.custos_transporte[cliente] + abertura
        escolhida = notebook["_escolha_rcl"](
            instance, cliente, candidatas, livre, 0.0, random.Random(cliente)
        )
        assert pontuacao[escolhida] == pontuacao.min()


def test_construcoes_do_grasp_ficam_abaixo_da_1a_tentativa_da_gulosa(notebook):
    # Com a abertura dividida pela demanda do cliente e α = 0,35, a lista aceitava
    # quase todas as facilidades abertas e as construções saíam acima da gulosa.
    instance = notebook["load_instance_from_txt"](I_50)

    _, _, gulosa = notebook["executar_gulosa_cflp"](instance, tentativas=1, seed=42)
    _, _, grasp, _ = notebook["grasp_cflp"](
        instance, reinicios=5, passos_busca=0, seed=42
    )

    assert grasp[-1] < gulosa[0]


@pytest.mark.parametrize("relativa", [0, -0.05, float("inf"), float("nan")])
def test_temperatura_relativa_invalida_gera_erro(notebook, relativa):
    with pytest.raises(ValueError, match="temperatura relativa"):
        notebook["grasp_sa_cflp"](
            notebook["instance"], reinicios=1, temperatura_relativa=relativa
        )

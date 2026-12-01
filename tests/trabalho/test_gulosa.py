import random
from pathlib import Path

I_100 = (
    Path(__file__).parents[2]
    / "metaheuristics"
    / "trabalho"
    / "inputs"
    / "I_100.txt"
)


def test_ruido_da_gulosa_e_proporcional_ao_custo(notebook):
    instance = notebook["instance"]
    escolher = notebook["_escolha_com_ruido"]
    relativo = notebook["RUIDO_RELATIVO"]
    livre = instance.capacidades.copy()
    candidatas = list(range(instance.n_facilidades))

    for cliente in range(instance.n_clientes):
        menor = instance.custos_transporte[cliente, candidatas].min()
        for seed in range(50):
            escolhida = escolher(
                instance, cliente, candidatas, livre, True, random.Random(seed)
            )
            custo = instance.custos_transporte[cliente, escolhida]
            assert custo <= menor * (1 + relativo)


def test_sem_aleatorizar_a_gulosa_escolhe_o_menor_custo(notebook):
    instance = notebook["instance"]
    livre = instance.capacidades.copy()
    candidatas = list(range(instance.n_facilidades))

    for cliente in range(instance.n_clientes):
        escolhida = notebook["_escolha_com_ruido"](
            instance, cliente, candidatas, livre, False, random.Random(0)
        )
        custos = instance.custos_transporte[cliente, candidatas]
        assert instance.custos_transporte[cliente, escolhida] == custos.min()


def test_reinicios_da_gulosa_melhoram_a_primeira_tentativa_na_i_100(notebook):
    # Com ruído absoluto de até 30, nenhum reinício superava a 1ª tentativa
    # na I_100, cujo custo unitário mais barato por cliente fica em torno de 4.
    instance = notebook["load_instance_from_txt"](I_100)

    _, _, historico = notebook["executar_gulosa_cflp"](
        instance, tentativas=60, seed=42
    )

    assert historico[-1] < historico[0]

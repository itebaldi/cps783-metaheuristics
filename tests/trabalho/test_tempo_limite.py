import time
from pathlib import Path

import pytest

I_50 = (
    Path(__file__).parents[2] / "metaheuristics" / "trabalho" / "inputs" / "I_50.txt"
)
METODOS = ("Gulosa", "GRASP", "GRASP + SA", "GRASP + SA com grafos", "GA")


@pytest.fixture(scope="module")
def i_50(notebook):
    return notebook["load_instance_from_txt"](I_50)


def _metodo(notebook, rotulo):
    return next(
        (executar, opcoes)
        for nome, executar, opcoes in notebook["configurar_metodos_grafos"](None)
        if nome == rotulo
    )


@pytest.mark.parametrize("rotulo", METODOS)
def test_metodo_sem_orcamento_para_pelo_tempo(notebook, i_50, rotulo):
    executar, opcoes = _metodo(notebook, rotulo)
    cronometro = notebook["Cronometro"](0.5)

    alocacao, abertas, historico = executar(
        i_50, seed=42, max_avaliacoes=None, cronometro=cronometro, **opcoes
    )[:3]

    assert notebook["validar_solucao"](i_50, alocacao, abertas)[0]
    resumo = cronometro.resumo()
    assert 0.5 <= resumo["tempo_total_s"] < 1.5
    assert resumo["custo_inicial"] >= historico[-1]
    assert resumo["historico"][-1][1] == historico[-1]
    # No GA, a melhor pode ter surgido antes de a população inicial ficar completa
    assert resumo["tempo_inicial_s"] <= resumo["tempo_total_s"]
    assert resumo["tempo_best_s"] <= resumo["tempo_total_s"]
    # O GA pode não completar nenhuma geração em 0,5 s
    assert resumo["iteracoes"] >= (0 if rotulo == "GA" else 1)
    assert sum(resumo["fases"].values()) <= resumo["tempo_total_s"]


def test_tempo_antes_e_depois_do_metodo_nao_conta(notebook, i_50):
    executar, opcoes = _metodo(notebook, "Gulosa")
    cronometro = notebook["Cronometro"](0.3)
    time.sleep(0.5)

    executar(i_50, max_avaliacoes=None, cronometro=cronometro, **opcoes)
    decorrido = cronometro.decorrido()
    time.sleep(0.2)

    assert 0.3 <= decorrido < 1.0
    assert cronometro.decorrido() == decorrido


@pytest.mark.parametrize("rotulo", METODOS)
def test_metodo_sem_criterio_de_parada_e_recusado(notebook, i_50, rotulo):
    executar, opcoes = _metodo(notebook, rotulo)

    with pytest.raises(ValueError, match="critério de parada"):
        executar(i_50, max_avaliacoes=None, **opcoes)

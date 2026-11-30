import numpy as np

METODOS = ("Gulosa", "GRASP", "GRASP + SA", "GRASP + SA com grafos", "GA")


def _registro(metodo: str, semente: int, historico: list[list[float]]) -> dict:
    custo = historico[-1][1]
    return {
        "metodo": metodo,
        "semente": semente,
        "custo_best": custo,
        "tempo_limite_s": 2.0,
        "tempo_total_s": 2.0,
        "historico": historico,
        "progresso": [] if metodo == "Gulosa" else [[1, custo + 10], [3, custo]],
    }


def _registros() -> list[dict]:
    # Históricos de tamanhos diferentes, como numa parada por tempo
    return [
        _registro(metodo, 1, [[0.1, 130.0], [0.9, 100.0]]) for metodo in METODOS
    ] + [_registro(metodo, 2, [[0.4, 105.0]]) for metodo in METODOS]


def test_salvar_graficos_grafos_salva_os_tres_pngs(notebook, tmp_path):
    caminhos = notebook["salvar_graficos_grafos"](
        "I_teste", _registros(), tmp_path, mostrar=False
    )

    assert [caminho.name for caminho in caminhos] == [
        "boxplot_custos.png",
        "convergencia_media.png",
        "progresso_iteracoes.png",
    ]
    assert all(caminho.exists() for caminho in caminhos)


def test_salvar_convergencia_rodada_salva_o_png(notebook, tmp_path):
    caminho = notebook["salvar_convergencia_rodada"](
        "I_teste", 1, _registros()[:5], tmp_path / "seed_1" / "convergencia.png"
    )

    assert caminho.exists()


def test_melhor_custo_no_tempo_e_uma_funcao_em_degrau(notebook):
    grade = np.array([0.0, 1.0, 2.0, 3.0, 4.0])

    valores = notebook["melhor_custo_no_tempo"]([[1.0, 10.0], [3.0, 7.0]], grade)

    assert np.isnan(valores[0])
    assert valores[1:].tolist() == [10.0, 10.0, 7.0, 7.0]

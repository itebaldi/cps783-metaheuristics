import json

import pytest


def _registro(semente: int, custo: int, fim: str, metodo: str = "GRASP") -> dict:
    return {
        "instancia": "I_50",
        "metodo": metodo,
        "semente": semente,
        "status": "ok",
        "custo_best": custo,
        "fim": fim,
    }


def test_salvar_rodada_grava_na_pasta_da_data_e_da_semente(notebook, tmp_path):
    caminho = notebook["salvar_rodada"](
        _registro(42, 100, "2026-12-01T10:00:00.000-03:00", "GRASP + SA com grafos"),
        tmp_path,
        "2026-12-01",
    )

    assert (
        caminho
        == tmp_path / "2026-12-01" / "I_50" / "seed_42" / "grasp_sa_grafos.json"
    )
    assert json.loads(caminho.read_text(encoding="utf-8"))["custo_best"] == 100
    assert not list(tmp_path.rglob("*.tmp"))


def test_carregar_rodadas_junta_datas_e_fica_com_a_mais_recente(notebook, tmp_path):
    salvar = notebook["salvar_rodada"]
    salvar(
        _registro(42, 100, "2026-12-01T10:00:00.000-03:00"), tmp_path, "2026-12-01"
    )
    salvar(
        _registro(101, 110, "2026-12-01T11:00:00.000-03:00"), tmp_path, "2026-12-01"
    )
    # A mesma rodada repetida noutro dia, num fuso diferente (Colab usa UTC)
    salvar(
        _registro(42, 90, "2026-12-02T09:00:00.000+00:00"), tmp_path, "2026-12-02"
    )

    rodadas, substituicoes = notebook["carregar_rodadas"](tmp_path)

    assert set(rodadas) == {("I_50", "GRASP", 42), ("I_50", "GRASP", 101)}
    assert rodadas["I_50", "GRASP", 42]["custo_best"] == 90
    assert [(velha.parts[-4], nova.parts[-4]) for velha, nova in substituicoes] == [
        ("2026-12-01", "2026-12-02")
    ]


def test_rodadas_de_teste_ficam_fora_da_base_oficial(notebook, tmp_path):
    base_testes = notebook["diretorio_base"](tmp_path, 0.02)
    notebook["salvar_rodada"](
        _registro(42, 100, "2026-12-01T10:00:00.000-03:00"),
        base_testes,
        "2026-12-01",
    )

    assert base_testes == tmp_path / "_testes"
    assert notebook["diretorio_base"](tmp_path, 1.0) == tmp_path
    assert notebook["carregar_rodadas"](tmp_path)[0] == {}
    assert len(notebook["carregar_rodadas"](base_testes)[0]) == 1


def test_sementes_da_instancia_usa_o_config_ou_a_quantidade_pedida(notebook):
    sementes_da_instancia, sementes = (
        notebook["sementes_da_instancia"],
        notebook["SEMENTES"],
    )
    entrada = {"name": "I_50", "n_seeds": 10}

    assert sementes_da_instancia(entrada) == sementes[:10]
    assert sementes_da_instancia(entrada, 3) == sementes[:3]
    for invalida in (0, len(sementes) + 1):
        with pytest.raises(ValueError, match="sementes"):
            sementes_da_instancia(entrada, invalida)

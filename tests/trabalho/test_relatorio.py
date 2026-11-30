import csv

import pytest

CONFIG = [
    {"name": "I_A", "path": "a.txt", "max_time_per_mh": 10, "n_seeds": 3},
    {"name": "I_B", "path": "b.txt", "max_time_per_mh": 20, "n_seeds": 3},
]


def _registro(
    metodo: str,
    semente: int,
    inicial: int,
    best: int,
    tempo: float,
    instancia: str = "I_A",
    status: str = "ok",
) -> dict:
    registro = {
        "instancia": instancia,
        "metodo": metodo,
        "semente": semente,
        "status": status,
        "tempo_limite_s": 10.0,
        "fim": f"2026-12-01T10:00:0{semente % 10}.000-03:00",
    }
    if status == "ok":
        registro |= {
            "custo_inicial": inicial,
            "custo_best": best,
            "tempo_total_s": tempo,
            "tempo_inicial_s": 0.5,
            "tempo_best_s": 2.0,
            "avaliacoes": 100,
            "iteracoes": 4,
            "fases": {"construcao": 3.0},
        }
    else:
        registro |= {"erro": "sem solução", "tempo_total_s": tempo}
    return registro


def _grasp() -> list[dict]:
    return [
        _registro("GRASP", 1, 120, 100, 10.0),
        _registro("GRASP", 2, 110, 104, 11.0),
        _registro("GRASP", 3, 130, 96, 12.0),
        _registro("GRASP", 4, 0, 0, 10.0, status="falhou"),
    ]


def test_resumo_calcula_as_colunas_do_relatorio_final(notebook):
    linha = notebook["resumir_rodadas"](_grasp(), bks=90)

    assert linha["BIni"] == 110
    assert linha["Best"] == 96
    assert linha["Gap"] == pytest.approx((110 - 96) / 96 * 100)
    assert linha["Max"] == 104
    assert linha["AvgV"] == pytest.approx(100)
    assert linha["StdV"] == pytest.approx(4)  # amostral: n - 1
    assert linha["AvgT"] == pytest.approx(11)
    assert (linha["Rodadas"], linha["Falhas"]) == (3, 1)
    assert linha["GapBKS"] == pytest.approx((96 - 90) / 90 * 100)
    assert (linha["Hits"], linha["SeedBest"]) == (1, 3)
    assert linha["AvgT_construcao"] == pytest.approx(3)


def test_linhas_seguem_a_ordem_do_config_e_dos_metodos(notebook):
    registros = [
        _registro("GA", 1, 150, 140, 20.0, instancia="I_B"),
        *_grasp(),
        _registro("Gulosa", 1, 120, 120, 10.0),
    ]
    rodadas = {(r["instancia"], r["metodo"], r["semente"]): r for r in registros}

    linhas = notebook["linhas_relatorio"](rodadas, CONFIG)

    assert [(linha["Instancia"], linha["Metodo"]) for linha in linhas] == [
        ("I_A", "Gulosa"),
        ("I_A", "GRASP"),
        ("I_B", "GA"),
    ]
    # O BKS da I_A é o melhor entre os métodos: 96, do GRASP
    assert linhas[0]["GapBKS"] == pytest.approx((120 - 96) / 96 * 100)


def test_gerar_relatorios_exporta_csv_markdown_e_latex(notebook, tmp_path):
    for registro in _grasp():
        notebook["salvar_rodada"](registro, tmp_path, "2026-12-01")

    notebook["gerar_relatorios"](tmp_path, CONFIG)

    with open(tmp_path / "relatorio_final.csv", encoding="utf-8") as arquivo:
        cabecalho, linha = list(csv.reader(arquivo))
    assert cabecalho == [
        "Instancia",
        "Metodo",
        "BIni",
        "Best",
        "Gap",
        "Max",
        "AvgV",
        "StdV",
        "AvgT",
    ]
    assert linha[:4] == ["I_A", "GRASP", "110", "96"]
    markdown = (tmp_path / "relatorio_final.md").read_text(encoding="utf-8")
    assert (
        "| Instância | BIni | Best | Gap (%) | Max | AvgV | StdV | AvgT (s) |"
        in markdown
    )
    assert "| I_A | 110 | 96 | 14,58 | 104 | 100,00 | 4,00 | 11,00 |" in markdown
    latex = (tmp_path / "relatorio_final.tex").read_text(encoding="utf-8")
    assert r"\toprule" in latex and r"I\_A & 110 & 96 & 14,58" in latex
    for nome in (
        "relatorio_intermediario.csv",
        "relatorio_intermediario.md",
        "parametros.md",
    ):
        assert (tmp_path / nome).exists()


def test_valor_br_usa_ponto_de_milhar_e_virgula_decimal(notebook):
    valor_br = notebook["valor_br"]

    assert valor_br(1234567) == "1.234.567"
    assert valor_br(1234.5) == "1.234,50"
    assert valor_br(None) == "-"

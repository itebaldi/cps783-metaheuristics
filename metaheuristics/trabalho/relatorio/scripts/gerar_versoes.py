"""Gera as tabelas e os gráficos dos resultados de cada versão (Anexo do artigo).

Uso, a partir de relatorio/:  python3 scripts/gerar_versoes.py

Fontes:
  Versão 0   dados/versao_0_toy.csv (saída do Colab de 20/11)
  Versão 1   ../servidor/Test_Instance_MultiF/resultados_multif_cpu/rodadas_multif.csv
  Versão 2   ../servidor/Test_Instance_MultiF/resultados_multif_cpu_v2/ajustado/rodadas_multif.csv
  Versão 3   ../servidor/Test_Instance_MultiF/plots_V3_scipy/comparativo_V3_scipy.csv
             (só média e melhor custo; troque pelo rodadas_multif.csv da V3 quando
             ele estiver em resultados_multif_cpu_v3/)

Escreve:
  tables/versao_<n>.tex          tabela de resultados de cada versão
  figures/versao_<n>.pdf e .tex  gráfico de cada versão com mais de uma instância

A distância ao melhor (AvgGapBKS) usa a mesma conta de ``resumir_rodadas`` no
notebook: (custo médio do método − menor Best da instância entre os métodos da
versão) / menor Best.
"""

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
SERVIDOR = RAIZ.parent / "servidor" / "Test_Instance_MultiF"
COMPARATIVO_V3 = SERVIDOR / "plots_V3_scipy" / "comparativo_V3_scipy.csv"

METODOS_5 = ["Gulosa", "GRASP", "GRASP + SA", "GRASP + SA com grafos", "GA"]
METODOS_6 = ["Gulosa", "GRASP", "GRASP + SA", "GRASP com grafos",
             "GRASP + SA com grafos", "GA"]
ROTULOS_LEGENDA = {
    "Gulosa": "Gulosa",
    "GRASP": "GRASP",
    "GRASP + SA": "GRASP + SA",
    "GRASP com grafos": "GRASP · grafos",
    "GRASP + SA com grafos": "GRASP + SA · grafos",
    "GA": "GA",
}
ROTULOS_TABELA = {
    **ROTULOS_LEGENDA,
    "GRASP com grafos": "GRASP grafos",
    "GRASP + SA com grafos": "GRASP + SA grafos",
}
# Nomes dos métodos no comparativo_V3_scipy.csv
NOMES_COMPARATIVO = {
    "Guloso": "Gulosa",
    "GRASP": "GRASP",
    "GRASP+SA": "GRASP + SA",
    "GRASP_grafos": "GRASP com grafos",
    "GRASP+SA_grafos": "GRASP + SA com grafos",
    "GA": "GA",
}
# Mesmos estilos da figura de referência da equipe
ESTILOS = {
    "Gulosa": dict(color="#1d4f9f", linestyle=(0, (5, 3)), marker="s",
                   markerfacecolor="white"),
    "GRASP": dict(color="#a8460f", linestyle="-", marker="o",
                  markerfacecolor="none"),
    "GRASP + SA": dict(color="#8c1d58", linestyle=(0, (3, 2, 1, 2)), marker="x"),
    "GRASP com grafos": dict(color="#0f8b8d", linestyle="-", marker="v",
                             markerfacecolor="white"),
    "GRASP + SA com grafos": dict(color="#1d7a4e", linestyle=(0, (1, 2)),
                                  marker="^", markerfacecolor="white"),
    "GA": dict(color="#161a22", linestyle=(0, (6, 2, 1, 2)), marker="D",
               markerfacecolor="white"),
}

VERSOES = [
    dict(
        numero=0,
        titulo="Versão 0",
        dados=DADOS / "versao_0_toy.csv",
        formato="por_semente",
        metodos=METODOS_5,
        legenda_tabela=(
            "Melhor custo de cada rodada na instância \\textit{toy} na Versão 0, "
            "com orçamento de 400 avaliações viáveis por rodada."
        ),
    ),
    dict(
        numero=1,
        titulo="Versão 1",
        dados=SERVIDOR / "resultados_multif_cpu" / "rodadas_multif.csv",
        formato="rodadas",
        metodos=METODOS_5,
        legenda_tabela=(
            "Custo médio e melhor custo das 10 sementes por instância "
            "na Versão 1, antes da correção da lista restrita."
        ),
        legenda_figura=(
            "Distância do custo médio de cada método ao menor custo "
            "encontrado na instância, na Versão 1."
        ),
    ),
    dict(
        numero=2,
        titulo="Versão 2",
        dados=SERVIDOR / "resultados_multif_cpu_v2" / "ajustado" / "rodadas_multif.csv",
        formato="rodadas",
        metodos=METODOS_5,
        legenda_tabela=(
            "Custo médio e melhor custo das 10 sementes por instância "
            "na Versão 2, depois da correção da lista restrita e da temperatura do SA."
        ),
        legenda_figura=(
            "Distância do custo médio de cada método ao menor custo "
            "encontrado na instância, na Versão 2."
        ),
    ),
    dict(
        numero=3,
        titulo="Versão 3",
        dados=COMPARATIVO_V3,
        formato="comparativo",
        metodos=METODOS_6,
        legenda_tabela=(
            "Custo médio e melhor custo das 10 sementes por instância "
            "na Versão 3, com o movimento de fechamento ou troca de facilidades e o novo GA."
        ),
        legenda_figura=(
            "Distância do custo médio de cada método ao menor custo "
            "encontrado na instância, na Versão 3."
        ),
    ),
]

# {instância: {método: (custo médio, melhor custo)}}
Resumo = dict[str, dict[str, tuple[float, int]]]


def numero_br(valor: float, casas: int = 0) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def nome_instancia(bruto: str) -> str:
    return bruto.removeprefix("Instancia")


def ordem_instancia(nome: str) -> int:
    return 0 if nome == "toy" else int(nome.split("_")[1])


def ordenar(resumo: dict) -> dict:
    return dict(sorted(resumo.items(), key=lambda item: ordem_instancia(item[0])))


def ler_rodadas(caminho: Path, metodos: list[str]) -> Resumo:
    custos: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    with caminho.open(encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            custos[nome_instancia(linha["Inst"])][linha["MH"]].append(int(linha["Best"]))
    resumo: Resumo = {}
    for instancia, por_metodo in custos.items():
        for metodo in metodos:
            assert len(por_metodo[metodo]) == 10, (caminho.name, instancia, metodo)
        resumo[instancia] = {m: (mean(por_metodo[m]), min(por_metodo[m])) for m in metodos}
    return ordenar(resumo)


def ler_comparativo(caminho: Path = COMPARATIVO_V3) -> list[dict]:
    """Linhas do comparativo da V3 com o SciPy, com os nomes de método do artigo."""
    with caminho.open(encoding="utf-8") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    for linha in linhas:
        linha["Metodo"] = NOMES_COMPARATIVO[linha["MH"]]
    return linhas


def resumo_comparativo(caminho: Path, metodos: list[str]) -> Resumo:
    resumo: Resumo = defaultdict(dict)
    for linha in ler_comparativo(caminho):
        resumo[linha["Inst"]][linha["Metodo"]] = (
            float(linha["AvgV_V3"]), int(float(linha["Best_V3"]))
        )
    for instancia, por_metodo in resumo.items():
        assert set(por_metodo) == set(metodos), (caminho.name, instancia)
    return ordenar(resumo)


def ler_por_semente(caminho: Path, metodos: list[str]) -> tuple[list[int], dict[str, list[int]]]:
    with caminho.open(encoding="utf-8") as arquivo:
        linhas = [linha for linha in arquivo if not linha.startswith("#")]
    leitor = list(csv.DictReader(linhas))
    sementes = [int(linha["Semente"]) for linha in leitor]
    return sementes, {m: [int(linha[m]) for linha in leitor] for m in metodos}


def distancias(resumo: Resumo, metodos: list[str]) -> dict[str, list[float]]:
    """AvgGapBKS (%) de cada método, na ordem das instâncias."""
    resultado: dict[str, list[float]] = {m: [] for m in metodos}
    for por_metodo in resumo.values():
        melhor = min(por_metodo[m][1] for m in metodos)
        for metodo in metodos:
            resultado[metodo].append((por_metodo[metodo][0] - melhor) / melhor * 100)
    return resultado


def negrito_se(texto: str, condicao: bool) -> str:
    return f"\\textbf{{{texto}}}" if condicao else texto


def tabela_por_semente(versao: dict, sementes: list[int], custos: dict[str, list[int]]) -> str:
    metodos = versao["metodos"]
    medias = {m: mean(custos[m]) for m in metodos}
    menor_media = min(medias.values())
    linhas = [
        f"{semente} & " + " & ".join(numero_br(custos[m][k]) for m in metodos) + " \\\\"
        for k, semente in enumerate(sementes)
    ]
    media = "Média & " + " & ".join(
        negrito_se(numero_br(medias[m], 1), abs(medias[m] - menor_media) < 1e-9)
        for m in metodos
    ) + " \\\\"
    melhor = "Melhor & " + " & ".join(numero_br(min(custos[m])) for m in metodos) + " \\\\"
    cabecalho = "Semente & " + " & ".join(ROTULOS_TABELA[m] for m in metodos) + " \\\\"
    return "\n".join([
        "\\begin{table}[!htbp]",
        "\\centering",
        f"\\caption{{{versao['legenda_tabela']}}}",
        f"\\label{{tab:versao-{versao['numero']}}}",
        "\\footnotesize",
        "\\begin{tabular}{l" + "r" * len(metodos) + "}",
        "\\toprule",
        cabecalho,
        "\\midrule",
        *linhas,
        "\\midrule",
        media,
        melhor,
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ])


def tabela_por_instancia(versao: dict, resumo: Resumo) -> str:
    metodos = versao["metodos"]
    seis = len(metodos) > 5
    grupos = " & ".join(
        f"\\multicolumn{{2}}{{c}}{{{ROTULOS_TABELA[m]}}}" for m in metodos
    )
    regras = " ".join(f"\\cmidrule(lr){{{2 + 2 * k}-{3 + 2 * k}}}" for k in range(len(metodos)))
    subtitulos = "Instância & " + " & ".join("Média & Melhor" for _ in metodos) + " \\\\"
    linhas = []
    for instancia, por_metodo in resumo.items():
        menor_media = min(por_metodo[m][0] for m in metodos)
        celulas = []
        for metodo in metodos:
            media, melhor = por_metodo[metodo]
            celulas.append(negrito_se(numero_br(media), abs(media - menor_media) < 1e-9))
            celulas.append(numero_br(melhor))
        nome_latex = instancia.replace("_", "\\_")
        linhas.append(f"{nome_latex} & " + " & ".join(celulas) + " \\\\")
    return "\n".join([
        "\\begin{table}[!htbp]",
        "\\centering",
        f"\\caption{{{versao['legenda_tabela']}}}",
        f"\\label{{tab:versao-{versao['numero']}}}",
        "\\scriptsize" if seis else "\\footnotesize",
        f"\\setlength{{\\tabcolsep}}{{{'2.2' if seis else '2.6'}pt}}",
        "\\begin{tabular}{l" + "rr" * len(metodos) + "}",
        "\\toprule",
        f" & {grupos} \\\\",
        regras,
        subtitulos,
        "\\midrule",
        *linhas,
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ])


def grafico_linhas(titulo: str, subtitulo: str, instancias: list[str],
                   series: dict[str, list[float]], nome: str, legenda: str,
                   rotulo: str) -> None:
    """Gráfico de linhas no estilo da figura de referência da equipe.

    Escreve figures/<nome>.pdf e o invólucro figures/<nome>.tex.
    """
    metodos = list(series)
    seis = len(metodos) > 5
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
    # 6 polegadas = largura do texto no modelo da SBPO, para a fonte sair no
    # tamanho real no PDF
    fig = plt.figure(figsize=(6.0, 3.0 if seis else 2.75))
    ax = fig.add_axes((0.075, 0.11, 0.915, 0.53) if seis else (0.075, 0.12, 0.915, 0.58))
    xs = range(len(instancias))
    for metodo in metodos:
        ax.plot(xs, series[metodo], label=ROTULOS_LEGENDA[metodo], linewidth=1.4,
                markersize=4.5, markeredgewidth=1.1, **ESTILOS[metodo])
    ax.set_xticks(list(xs), instancias)
    ax.tick_params(axis="x", labelsize=7.5, length=2.5)
    ax.tick_params(axis="y", labelsize=7.5, length=0, colors="#3b4252")
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_ylim(bottom=-max(max(s) for s in series.values()) * 0.04)
    ax.grid(axis="y", color="#d8dee9", linewidth=0.7)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.set_xlim(-0.4, len(instancias) - 0.6)

    fig.text(0.5, 0.955, titulo, ha="center", va="center",
             fontsize=10.5, fontweight="bold", color="#1b2433")
    fig.legend(*ax.get_legend_handles_labels(), loc="center", ncol=3 if seis else 5,
               bbox_to_anchor=(0.5, 0.835 if seis else 0.855), frameon=False,
               fontsize=8, handlelength=3.2, columnspacing=1.6)
    fig.text(0.075, 0.695 if seis else 0.755, subtitulo,
             ha="left", va="center", fontsize=8.5, color="#1b2433")

    saida = RAIZ / "figures" / f"{nome}.pdf"
    fig.savefig(saida)
    plt.close(fig)
    (RAIZ / "figures" / f"{nome}.tex").write_text(
        "\n".join([
            "\\begin{figure}[!htbp]",
            "\\centering",
            f"\\includegraphics[width=\\textwidth]{{figures/{nome}.pdf}}",
            f"\\caption{{{legenda}}}",
            f"\\label{{{rotulo}}}",
            "\\end{figure}",
            "",
        ]),
        encoding="utf-8",
    )
    print(saida.relative_to(RAIZ))


def main() -> None:
    for versao in VERSOES:
        metodos = versao["metodos"]
        caminho = Path(versao["dados"])
        if versao["formato"] == "por_semente":
            sementes, custos = ler_por_semente(caminho, metodos)
            texto = tabela_por_semente(versao, sementes, custos)
            print(versao["titulo"], "médias:", {m: round(mean(custos[m]), 1) for m in metodos})
        else:
            if versao["formato"] == "rodadas":
                resumo = ler_rodadas(caminho, metodos)
            else:
                resumo = resumo_comparativo(caminho, metodos)
            texto = tabela_por_instancia(versao, resumo)
            gaps = distancias(resumo, metodos)
            for metodo in metodos:
                print(versao["titulo"], f"{metodo:22s}",
                      " ".join(f"{g:5.1f}" for g in gaps[metodo]))
            grafico_linhas(
                versao["titulo"], "Distância do custo médio ao menor Best da instância",
                list(resumo), gaps, f"versao_{versao['numero']}",
                versao["legenda_figura"], f"fig:versao-{versao['numero']}",
            )
        saida = RAIZ / "tables" / f"versao_{versao['numero']}.tex"
        saida.write_text(texto, encoding="utf-8")
        print(saida.relative_to(RAIZ))


if __name__ == "__main__":
    main()

"""Gera as tabelas e os gráficos dos resultados de cada versão (Apêndice do artigo).

Uso, a partir de relatorio/:  python3 scripts/gerar_versoes.py

Lê os CSVs de dados/ e escreve:
  tables/versao_<n>.tex          tabela de resultados de cada versão
  figures/versao_<n>.pdf e .tex  gráfico de cada versão com mais de uma instância

A distância ao melhor (AvgGapBKS) usa a mesma conta de ``resumir_rodadas`` no
notebook: (custo médio do método − menor Best da instância entre os cinco
métodos) / menor Best.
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

METODOS = ["Gulosa", "GRASP", "GRASP + SA", "GRASP + SA com grafos", "GA"]
ROTULOS_LEGENDA = {
    "Gulosa": "Gulosa",
    "GRASP": "GRASP",
    "GRASP + SA": "GRASP + SA",
    "GRASP + SA com grafos": "GRASP + SA · grafos",
    "GA": "GA",
}
ROTULOS_TABELA = {**ROTULOS_LEGENDA, "GRASP + SA com grafos": "GRASP + SA grafos"}
# Mesmos estilos da figura de referência da equipe
ESTILOS = {
    "Gulosa": dict(color="#1d4f9f", linestyle=(0, (5, 3)), marker="s",
                   markerfacecolor="white"),
    "GRASP": dict(color="#a8460f", linestyle="-", marker="o",
                  markerfacecolor="none"),
    "GRASP + SA": dict(color="#8c1d58", linestyle=(0, (3, 2, 1, 2)), marker="x"),
    "GRASP + SA com grafos": dict(color="#1d7a4e", linestyle=(0, (1, 2)),
                                  marker="^", markerfacecolor="white"),
    "GA": dict(color="#161a22", linestyle=(0, (6, 2, 1, 2)), marker="D",
               markerfacecolor="white"),
}

VERSOES = [
    dict(
        numero=1,
        titulo="Primeira versão",
        dados="primeira_versao_toy.csv",
        formato="por_semente",
        legenda_tabela=(
            "Primeira versão: melhor custo de cada rodada na instância \\textit{toy}, "
            "com orçamento de 400 avaliações viáveis por rodada."
        ),
    ),
    dict(
        numero=2,
        titulo="Segunda versão",
        dados="segunda_versao_rodadas.csv",
        formato="rodadas",
        legenda_tabela=(
            "Segunda versão: custo médio e melhor custo das 10 sementes por "
            "instância, antes da correção da lista restrita."
        ),
        legenda_figura=(
            "Segunda versão: distância do custo médio de cada método ao menor "
            "custo encontrado na instância."
        ),
    ),
    dict(
        numero=3,
        titulo="Terceira versão",
        dados="terceira_versao_rodadas.csv",
        formato="rodadas",
        legenda_tabela=(
            "Terceira versão: custo médio e melhor custo das 10 sementes por "
            "instância, depois da correção da lista restrita e da temperatura do SA."
        ),
        legenda_figura=(
            "Terceira versão: distância do custo médio de cada método ao menor "
            "custo encontrado na instância."
        ),
    ),
]


def numero_br(valor: float, casas: int = 0) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def nome_instancia(bruto: str) -> str:
    return bruto.removeprefix("Instancia")


def ordem_instancia(nome: str) -> int:
    return 0 if nome == "toy" else int(nome.split("_")[1])


def ler_rodadas(caminho: Path) -> dict[str, dict[str, list[int]]]:
    """{instância: {método: [melhor custo de cada semente]}}"""
    custos: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    with caminho.open(encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            custos[nome_instancia(linha["Inst"])][linha["MH"]].append(int(linha["Best"]))
    for instancia, por_metodo in custos.items():
        for metodo in METODOS:
            assert len(por_metodo[metodo]) == 10, (caminho.name, instancia, metodo)
    return dict(sorted(custos.items(), key=lambda item: ordem_instancia(item[0])))


def ler_por_semente(caminho: Path) -> tuple[list[int], dict[str, list[int]]]:
    with caminho.open(encoding="utf-8") as arquivo:
        linhas = [linha for linha in arquivo if not linha.startswith("#")]
    leitor = list(csv.DictReader(linhas))
    sementes = [int(linha["Semente"]) for linha in leitor]
    return sementes, {m: [int(linha[m]) for linha in leitor] for m in METODOS}


def distancias(custos: dict[str, dict[str, list[int]]]) -> dict[str, list[float]]:
    """AvgGapBKS (%) de cada método, na ordem das instâncias."""
    resultado: dict[str, list[float]] = {m: [] for m in METODOS}
    for por_metodo in custos.values():
        melhor = min(min(por_metodo[m]) for m in METODOS)
        for metodo in METODOS:
            resultado[metodo].append((mean(por_metodo[metodo]) - melhor) / melhor * 100)
    return resultado


def negrito_se(texto: str, condicao: bool) -> str:
    return f"\\textbf{{{texto}}}" if condicao else texto


def tabela_por_semente(versao: dict, sementes: list[int], custos: dict[str, list[int]]) -> str:
    medias = {m: mean(custos[m]) for m in METODOS}
    menor_media = min(medias.values())
    linhas = [
        f"{semente} & " + " & ".join(numero_br(custos[m][k]) for m in METODOS) + " \\\\"
        for k, semente in enumerate(sementes)
    ]
    media = "Média & " + " & ".join(
        negrito_se(numero_br(medias[m], 1), abs(medias[m] - menor_media) < 1e-9)
        for m in METODOS
    ) + " \\\\"
    melhor = "Melhor & " + " & ".join(numero_br(min(custos[m])) for m in METODOS) + " \\\\"
    cabecalho = "Semente & " + " & ".join(ROTULOS_TABELA[m] for m in METODOS) + " \\\\"
    return "\n".join([
        "\\begin{table}[!htbp]",
        "\\centering",
        f"\\caption{{{versao['legenda_tabela']}}}",
        f"\\label{{tab:versao-{versao['numero']}}}",
        "\\footnotesize",
        "\\begin{tabular}{lrrrrr}",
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


def tabela_por_instancia(versao: dict, custos: dict[str, dict[str, list[int]]]) -> str:
    grupos = " & ".join(
        f"\\multicolumn{{2}}{{c}}{{{ROTULOS_TABELA[m]}}}" for m in METODOS
    )
    regras = " ".join(f"\\cmidrule(lr){{{2 + 2 * k}-{3 + 2 * k}}}" for k in range(len(METODOS)))
    subtitulos = "Instância & " + " & ".join("Média & Melhor" for _ in METODOS) + " \\\\"
    linhas = []
    for instancia, por_metodo in custos.items():
        medias = {m: mean(por_metodo[m]) for m in METODOS}
        menor_media = min(medias.values())
        celulas = []
        for metodo in METODOS:
            celulas.append(
                negrito_se(numero_br(medias[metodo]), abs(medias[metodo] - menor_media) < 1e-9)
            )
            celulas.append(numero_br(min(por_metodo[metodo])))
        nome_latex = instancia.replace("_", "\\_")
        linhas.append(f"{nome_latex} & " + " & ".join(celulas) + " \\\\")
    return "\n".join([
        "\\begin{table}[!htbp]",
        "\\centering",
        f"\\caption{{{versao['legenda_tabela']}}}",
        f"\\label{{tab:versao-{versao['numero']}}}",
        "\\footnotesize",
        "\\setlength{\\tabcolsep}{2.6pt}",
        "\\begin{tabular}{l" + "rr" * len(METODOS) + "}",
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


def grafico(versao: dict, custos: dict[str, dict[str, list[int]]]) -> None:
    instancias = list(custos)
    gaps = distancias(custos)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
    # 6 polegadas = largura do texto no modelo da SBPO, para a fonte sair no
    # tamanho real no PDF
    fig = plt.figure(figsize=(6.0, 2.75))
    ax = fig.add_axes((0.075, 0.12, 0.915, 0.58))
    xs = range(len(instancias))
    for metodo in METODOS:
        ax.plot(xs, gaps[metodo], label=ROTULOS_LEGENDA[metodo], linewidth=1.4,
                markersize=4.5, markeredgewidth=1.1, **ESTILOS[metodo])
    ax.set_xticks(list(xs), instancias)
    ax.tick_params(axis="x", labelsize=7.5, length=2.5)
    ax.tick_params(axis="y", labelsize=7.5, length=0, colors="#3b4252")
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_ylim(bottom=-max(max(g) for g in gaps.values()) * 0.04)
    ax.grid(axis="y", color="#d8dee9", linewidth=0.7)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.set_xlim(-0.4, len(instancias) - 0.6)

    fig.text(0.5, 0.955, versao["titulo"], ha="center", va="center",
             fontsize=10.5, fontweight="bold", color="#1b2433")
    fig.legend(*ax.get_legend_handles_labels(), loc="center", ncol=5,
               bbox_to_anchor=(0.5, 0.855), frameon=False, fontsize=8,
               handlelength=3.2, columnspacing=1.6)
    fig.text(0.075, 0.755, "Distância do custo médio ao menor Best da instância",
             ha="left", va="center", fontsize=8.5, color="#1b2433")

    saida = RAIZ / "figures" / f"versao_{versao['numero']}.pdf"
    fig.savefig(saida)
    plt.close(fig)
    (RAIZ / "figures" / f"versao_{versao['numero']}.tex").write_text(
        "\n".join([
            "\\begin{figure}[!htbp]",
            "\\centering",
            f"\\includegraphics[width=\\textwidth]{{figures/versao_{versao['numero']}.pdf}}",
            f"\\caption{{{versao['legenda_figura']}}}",
            f"\\label{{fig:versao-{versao['numero']}}}",
            "\\end{figure}",
            "",
        ]),
        encoding="utf-8",
    )
    print(saida.relative_to(RAIZ))


def main() -> None:
    for versao in VERSOES:
        caminho = DADOS / str(versao["dados"])
        if versao["formato"] == "por_semente":
            sementes, custos = ler_por_semente(caminho)
            texto = tabela_por_semente(versao, sementes, custos)
            resumo = {m: round(mean(custos[m]), 1) for m in METODOS}
            print(versao["titulo"], "médias:", resumo)
        else:
            custos = ler_rodadas(caminho)
            texto = tabela_por_instancia(versao, custos)
            gaps = distancias(custos)
            for metodo in METODOS:
                print(versao["titulo"], f"{metodo:22s}",
                      " ".join(f"{g:5.1f}" for g in gaps[metodo]))
            grafico(versao, custos)
        saida = RAIZ / "tables" / f"versao_{versao['numero']}.tex"
        saida.write_text(texto, encoding="utf-8")
        print(saida.relative_to(RAIZ))


if __name__ == "__main__":
    main()

"""Gera a tabela da referência do HiGHS e o gráfico da Versão 3 contra o limite inferior.

Uso, a partir de relatorio/:  python3 scripts/gerar_resultados.py

Fontes (em ../servidor/Test_Instance_MultiF/):
  plots_V3_scipy/comparativo_V3_scipy.csv         custos da V3 e campos do solver
  resultados_scipy/registro_execucao_scipy.md     tempos do solver
  resultados_multif_cpu_v3/resumo_multif.csv      resumo da V3 (opcional)
  rodadas das Versões 1 e 2, as mesmas de gerar_versoes.py

Escreve:
  tables/referencia_scipy.tex
  tables/resumo_v3.tex      só se o resumo da V3 existir
  figures/resultados_limite_inferior.pdf e .tex
  figures/grafos_vs_ga.pdf e .tex
  figures/evolucao_grasp.pdf, evolucao_grafos.pdf e evolucao_ga.pdf, com os .tex
      (evolução de cada método nas Versões 1 a 3, para o artigo resumido)

Também imprime os números citados no texto, para conferência.
"""

import csv
import re
from collections import defaultdict
from pathlib import Path
from typing import cast

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator

from gerar_versoes import (
    COMPARATIVO_V3, ESTILOS, METODOS_5, METODOS_6, NOMES_COMPARATIVO, RAIZ, ROTULOS_TABELA,
    SERVIDOR, VERSOES, grafico_linhas, ler_comparativo, ler_rodadas, nome_instancia,
    numero_br, ordem_instancia, resumo_comparativo,
)

REGISTRO_SCIPY = SERVIDOR / "resultados_scipy" / "registro_execucao_scipy.md"
RESUMO_V3 = SERVIDOR / "resultados_multif_cpu_v3" / "resumo_multif.csv"
# A tabela resumo é dividida em duas para caber na página.
PARTES_RESUMO = [
    ("\\textit{toy} a I\\_250", "tab:resumo-v3", lambda n: ordem_instancia(n) <= 250),
    ("I\\_300 a I\\_1000", "tab:resumo-v3-cont", lambda n: ordem_instancia(n) > 250),
]


def tempos_solver() -> dict[str, float]:
    """Tempo do solver por instância, em segundos, tirado do registro de execução."""
    texto = REGISTRO_SCIPY.read_text(encoding="utf-8")

    def numero(bruto: str) -> float:
        return float(bruto.replace(".", "").replace(",", "."))

    tempos = {
        f"I_{m.group(1)}": numero(m.group(2))
        for m in re.finditer(r"^\| `I_(\d+)` \| [\d.]+ \| ([\d.,]+) \|", texto, re.M)
    }
    # Toy e I_50 vêm do lote anterior, de 1.000 s, citado em prosa no registro
    for instancia in ("toy", "I_50"):
        achado = re.search(rf"\*\*([\d.,]+) s\*\* para `{instancia}`", texto)
        if achado:
            tempos[instancia] = numero(achado.group(1))
    return tempos


def grafico_grafos_vs_ga(instancias: list[str], por_instancia: dict) -> list[float]:
    """GRASP com grafos × GA: custos médios com as referências do HiGHS e diferença.

    Devolve a diferença por instância, 100 × (média do GA − média do GRASP com
    grafos) / média do GRASP com grafos.
    """
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
    fig = plt.figure(figsize=(6.0, 4.3))
    topo = fig.add_axes((0.12, 0.47, 0.87, 0.33))
    baixo = fig.add_axes((0.12, 0.08, 0.87, 0.28), sharex=topo)
    xs = list(range(len(instancias)))
    grafos = [por_instancia[i]["metodos"]["GRASP com grafos"][0] for i in instancias]
    ga = [por_instancia[i]["metodos"]["GA"][0] for i in instancias]
    inferior = [por_instancia[i]["inferior"] for i in instancias]
    viavel = [por_instancia[i]["viavel"] for i in instancias]
    topo.fill_between(xs, inferior, viavel, color="#e9e3f2", linewidth=0)
    topo.plot(xs, viavel, color="#7b4a9a", linestyle=(0, (1, 1.5)), marker="s",
              markersize=3.5, linewidth=1.3, label="HiGHS: solução viável")
    topo.plot(xs, inferior, color="#5e6b7d", linestyle=(0, (5, 2, 1, 2)), marker="^",
              markersize=3.8, linewidth=1.3, label="HiGHS: limite inferior")
    for metodo, valores in (("GRASP com grafos", grafos), ("GA", ga)):
        topo.plot(xs, valores, label=metodo, linewidth=1.4, markersize=4.2,
                  markeredgewidth=1.0, **ESTILOS[metodo])
    topo.yaxis.set_major_locator(MaxNLocator(nbins=4))
    topo.yaxis.set_major_formatter(FuncFormatter(lambda v, _: numero_br(v)))
    topo.set_ylabel("custo", fontsize=7.5, color="#3b4252")
    topo.tick_params(axis="x", labelbottom=False, length=2.5)

    diferenca = [(a - g) / g * 100 for a, g in zip(ga, grafos)]
    for x, d in zip(xs, diferenca):
        if abs(d) < 0.05:
            baixo.plot(x, 0, marker="o", color="#5e6b7d", markersize=3.5)
            continue
        cor = ESTILOS["GA"]["color"] if d < 0 else ESTILOS["GRASP com grafos"]["color"]
        baixo.vlines(x, 0, d, color=cor, linewidth=1.4)
        baixo.plot(x, d, marker="D" if d < 0 else "v", color=cor, markersize=4.2,
                   markerfacecolor="white" if d < 0 else cor, markeredgewidth=1.0)
        texto = ("+" if d > 0 else "−") + numero_br(abs(d), 1) + "%"
        baixo.text(x, d + (0.9 if d > 0 else -0.9), texto, ha="center",
                   va="bottom" if d > 0 else "top", fontsize=6.5, color=cor)
    baixo.axhline(0, color="#5e6b7d", linewidth=0.8)
    baixo.set_ylim(min(diferenca) - 3.2, max(diferenca) + 3.2)
    baixo.yaxis.set_major_locator(MaxNLocator(nbins=5))
    baixo.yaxis.set_major_formatter(FuncFormatter(
        lambda v, _: ("−" if v < 0 else "") + numero_br(abs(v)) + "%"))
    baixo.set_ylabel("GA em relação\nao GRASP com grafos", fontsize=7.5, color="#3b4252")
    rotulos = [i + ("*" if por_instancia[i]["status"] == "OTIMO" else "") for i in instancias]
    baixo.set_xticks(xs, rotulos)
    baixo.tick_params(axis="x", labelsize=7.5, length=2.5)

    for ax in (topo, baixo):
        ax.tick_params(axis="y", labelsize=7.5, length=0, colors="#3b4252")
        ax.grid(axis="y", color="#d8dee9", linewidth=0.7)
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
        ax.set_xlim(-0.4, len(instancias) - 0.6)

    fig.text(0.5, 0.965, "Versão 3", ha="center", va="center",
             fontsize=10.5, fontweight="bold", color="#1b2433")
    fig.legend(*topo.get_legend_handles_labels(), loc="center", ncol=4,
               bbox_to_anchor=(0.5, 0.915), frameon=False, fontsize=7.5,
               handlelength=3.0, columnspacing=1.3)
    fig.text(0.12, 0.845, "Custo médio do GRASP com grafos e do GA e intervalo do HiGHS",
             ha="left", va="center", fontsize=8.5, color="#1b2433")
    fig.text(0.12, 0.405,
             "Diferença entre as médias: acima de zero favorece o GRASP com grafos; "
             "abaixo, o GA",
             ha="left", va="center", fontsize=8.5, color="#1b2433")

    nome = "grafos_vs_ga"
    saida = RAIZ / "figures" / f"{nome}.pdf"
    fig.savefig(saida)
    plt.close(fig)
    (RAIZ / "figures" / f"{nome}.tex").write_text(
        "\n".join([
            "\\begin{figure}[!htbp]",
            "\\centering",
            f"\\includegraphics[width=\\textwidth]{{figures/{nome}.pdf}}",
            "\\caption{GRASP com grafos e GA na Versão 3, com as referências do HiGHS. "
            "* Ótimo comprovado.}",
            "\\label{fig:grafos-vs-ga}",
            "\\end{figure}",
            "",
        ]),
        encoding="utf-8",
    )
    print(saida.relative_to(RAIZ))
    return diferenca


def tabela_resumo_v3() -> None:
    """Tabela resumo da V3 no formato pedido: Inst | MH | BIni | Best | Gap | Max | Avg | Std | AvgT."""
    if not RESUMO_V3.exists():
        print(f"AVISO: {RESUMO_V3.relative_to(SERVIDOR.parent.parent)} não existe; "
              "tables/resumo_v3.tex não foi gerada.")
        return
    resumo: dict[str, dict[str, dict]] = defaultdict(dict)
    with RESUMO_V3.open(encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            metodo = NOMES_COMPARATIVO.get(linha["MH"], linha["MH"])
            resumo[nome_instancia(linha["Inst"])][metodo] = linha
    for instancia, por_metodo in resumo.items():
        assert set(por_metodo) == set(METODOS_6), (instancia, sorted(por_metodo))

    blocos = []
    for titulo, rotulo, filtro in PARTES_RESUMO:
        corpo = []
        instancias = sorted((i for i in resumo if filtro(i)), key=ordem_instancia)
        for posicao, instancia in enumerate(instancias):
            if posicao:
                corpo.append("\\midrule")
            menor_media = min(float(l["AvgV"]) for l in resumo[instancia].values())
            for k, metodo in enumerate(METODOS_6):
                l = resumo[instancia][metodo]
                media = numero_br(float(l["AvgV"]), 1)
                if float(l["AvgV"]) == menor_media:
                    media = f"\\textbf{{{media}}}"
                nome = instancia.replace("_", "\\_") if k == 0 else ""
                if nome == "toy":
                    nome = "\\textit{toy}"
                corpo.append(
                    f"{nome} & {ROTULOS_TABELA[metodo]} & "
                    f"{numero_br(float(l['BIni']))} & {numero_br(float(l['Best']))} & "
                    f"{numero_br(float(l['Gap']), 2)} & {numero_br(float(l['Max']))} & "
                    f"{media} & {numero_br(float(l['StdV']), 1)} & "
                    f"{numero_br(float(l['AvgT']), 1)} \\\\"
                )
        blocos += [
            "\\begin{table}[!htbp]",
            "\\centering",
            f"\\caption{{Resumo da Versão 3, {titulo}.}}",
            f"\\label{{{rotulo}}}",
            "\\scriptsize",
            "\\begin{tabular}{llrrrrrrr}",
            "\\toprule",
            "Instância & Método & BIni & Best & Gap (\\%) & Max & Avg & Std & AvgT (s) \\\\",
            "\\midrule",
            *corpo,
            "\\bottomrule",
            "\\end{tabular}",
            "\\end{table}",
            "",
        ]
    (RAIZ / "tables" / "resumo_v3.tex").write_text("\n".join(blocos), encoding="utf-8")
    print("tables/resumo_v3.tex")


# Gráficos achatados da evolução de cada método, um por seção do artigo resumido
EVOLUCAO = [
    ("GRASP", "evolucao_grasp", "fig:evolucao-grasp"),
    ("GRASP + SA com grafos", "evolucao_grafos", "fig:evolucao-grafos"),
    ("GA", "evolucao_ga", "fig:evolucao-ga"),
]
# Mesma paleta de versões nos três gráficos, do claro (V1) ao escuro (V3)
ESTILOS_VERSAO = {
    1: dict(color="#9ecae1", linestyle=(0, (4, 2)), marker="o", markersize=5.6,
            markerfacecolor="white", linewidth=1.3),
    2: dict(color="#4292c6", linestyle=(0, (5, 2, 1, 2)), marker="s", markersize=3.6,
            markerfacecolor="white", linewidth=1.3),
    3: dict(color="#08306b", linestyle="-", marker="D", markersize=3.6,
            markerfacecolor="#08306b", linewidth=1.6),
}


def graficos_evolucao() -> None:
    """Custo médio nas Versões 1, 2 e 3, com o intervalo do HiGHS.

    O intervalo vai do limite inferior à solução viável do HiGHS. O texto cita a
    distância ao limite inferior, que é impressa no fim para conferência.

    Gera figures/evolucao_*.pdf e .tex e imprime as faixas citadas no texto.
    """
    resumos = {
        1: ler_rodadas(cast(Path, VERSOES[1]["dados"]), METODOS_5),
        2: ler_rodadas(cast(Path, VERSOES[2]["dados"]), METODOS_5),
        3: resumo_comparativo(COMPARATIVO_V3, METODOS_6),
    }
    inferior, viavel = {}, {}
    for linha in ler_comparativo():
        inferior[linha["Inst"]] = float(linha["LimiteInferior_SciPy"])
        viavel[linha["Inst"]] = float(linha["Viavel_SciPy"])
    instancias = sorted((i for i in inferior if i != "toy"), key=ordem_instancia)

    def distancia(custo: float, instancia: str) -> float:
        return (custo - inferior[instancia]) / inferior[instancia] * 100

    def existe(versao: int, metodo: str) -> bool:
        return metodo in resumos[versao][instancias[0]]

    def serie(versao: int, metodo: str) -> list[float]:
        return [distancia(resumos[versao][i][metodo][0], i) for i in instancias]

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
    xs = list(range(len(instancias)))
    for metodo, nome, rotulo in EVOLUCAO:
        fig = plt.figure(figsize=(6.0, 2.1))
        ax = fig.add_axes((0.135, 0.12, 0.855, 0.70))
        lim_inf = [inferior[i] for i in instancias]
        sol_viavel = [viavel[i] for i in instancias]
        # Intervalo do HiGHS, com as cores e os traços do gráfico grafos_vs_ga
        ax.fill_between(xs, lim_inf, sol_viavel, color="#e9e3f2", linewidth=0)
        ax.plot(xs, lim_inf, color="#5e6b7d", linestyle=(0, (5, 2, 1, 2)), marker="^",
                markersize=3.4, linewidth=1.2, label="HiGHS: limite inferior")
        ax.plot(xs, sol_viavel, color="#7b4a9a",
                linestyle=(0, (1, 1.5)), marker="s", markersize=3.2, linewidth=1.2,
                label="HiGHS: solução viável")
        for versao, estilo in ESTILOS_VERSAO.items():
            ax.plot(xs, [resumos[versao][i][metodo][0] for i in instancias],
                    label=f"Versão {versao}", markeredgewidth=1.0, **estilo)
        ax.set_xticks(xs, instancias)
        ax.tick_params(axis="x", labelsize=7.5, length=2.5)
        ax.tick_params(axis="y", labelsize=7.5, length=0, colors="#3b4252")
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: numero_br(v)))
        ax.set_ylabel("custo médio", fontsize=7.5, color="#3b4252")
        topo = max(resumos[v][i][metodo][0] for v in ESTILOS_VERSAO for i in instancias)
        topo = max(topo, max(sol_viavel))
        ax.set_ylim(0, topo * 1.05)
        ax.grid(axis="y", color="#d8dee9", linewidth=0.7)
        ax.set_axisbelow(True)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
        ax.set_xlim(-0.4, len(instancias) - 0.6)
        alcas, textos = ax.get_legend_handles_labels()
        ordem = [2, 3, 4, 1, 0]  # versões primeiro, depois o HiGHS
        fig.legend([alcas[k] for k in ordem], [textos[k] for k in ordem], loc="center",
                   ncol=5, bbox_to_anchor=(0.53, 0.92), frameon=False, fontsize=7.2,
                   handlelength=2.4, handletextpad=0.5, columnspacing=1.0)

        saida = RAIZ / "figures" / f"{nome}.pdf"
        fig.savefig(saida)
        plt.close(fig)
        legenda = f"Custo médio do {metodo} nas Versões 1 a 3, com o intervalo do HiGHS."
        if metodo == "GA":
            legenda += " As curvas da Versão 1 e da Versão 2 coincidem."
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

    # Números citados no texto
    print("\n== Distância da média ao limite inferior (%) por versão, I_50 a I_1000")
    for metodo in METODOS_6:
        partes = []
        for versao in (1, 2, 3):
            if existe(versao, metodo):
                valores = serie(versao, metodo)
                partes.append(f"V{versao} {min(valores):5.1f}..{max(valores):5.1f}")
        print(f"  {metodo:22s} " + "   ".join(partes))
    print("\n== Redução do custo médio entre versões (% da versão anterior)")
    for metodo in METODOS_5:
        partes = []
        for a, b in ((1, 2), (2, 3)):
            valores = [
                (resumos[a][i][metodo][0] - resumos[b][i][metodo][0]) / resumos[a][i][metodo][0] * 100
                for i in instancias
            ]
            partes.append(f"V{a}->V{b} {min(valores):5.1f}..{max(valores):5.1f}")
        print(f"  {metodo:22s} " + "   ".join(partes))
    print("\n== Solução viável do HiGHS acima do limite inferior (%)")
    print("  ", {i: round(distancia(viavel[i], i), 1) for i in instancias})


def main() -> None:
    linhas = ler_comparativo()
    por_instancia: dict[str, dict] = defaultdict(lambda: {"metodos": {}})
    for linha in linhas:
        dados = por_instancia[linha["Inst"]]
        dados["status"] = linha["Status_SciPy"]
        dados["viavel"] = float(linha["Viavel_SciPy"])
        dados["inferior"] = float(linha["LimiteInferior_SciPy"])
        dados["metodos"][linha["Metodo"]] = (float(linha["AvgV_V3"]), float(linha["Best_V3"]))
    instancias = sorted(por_instancia, key=ordem_instancia)
    tempos = tempos_solver()
    faltando = [i for i in instancias if i not in tempos]
    assert not faltando, f"Sem tempo do solver para {faltando}"

    # Tabela da referência
    corpo = []
    for instancia in instancias:
        dados = por_instancia[instancia]
        melhor_mh = min(best for _, best in dados["metodos"].values())
        otimo = dados["status"] == "OTIMO"
        situacao = "ótimo" if otimo else "limite de tempo"
        distancia = (melhor_mh - dados["inferior"]) / dados["inferior"] * 100
        corpo.append(
            f"{instancia.replace('_', chr(92) + '_')} & {situacao} & "
            f"{numero_br(dados['viavel'])} & {numero_br(dados['inferior'])} & "
            f"{numero_br(melhor_mh)} & {numero_br(distancia, 1)} & "
            f"{numero_br(tempos[instancia], 1 if tempos[instancia] < 100 else 0)} \\\\"
        )
    tabela = "\n".join([
        "\\begin{table}[!htbp]",
        "\\centering",
        "\\caption{Referência obtida com o HiGHS.}",
        "\\label{tab:referencia-scipy}",
        "\\footnotesize",
        "\\begin{tabular}{llrrrrr}",
        "\\toprule",
        " & & Solução & Limite & Melhor & Distância & Tempo \\\\",
        "Instância & Situação & viável & inferior & da V3 & (\\%) & (s) \\\\",
        "\\midrule",
        *corpo,
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ])
    (RAIZ / "tables" / "referencia_scipy.tex").write_text(tabela, encoding="utf-8")
    print("tables/referencia_scipy.tex")

    # Gráfico: distância do custo médio ao limite inferior
    series = {m: [] for m in METODOS_6}
    for instancia in instancias:
        dados = por_instancia[instancia]
        for metodo in METODOS_6:
            media = dados["metodos"][metodo][0]
            series[metodo].append((media - dados["inferior"]) / dados["inferior"] * 100)
    grafico_linhas(
        "Versão 3", "Distância do custo médio ao limite inferior do HiGHS",
        instancias, series, "resultados_limite_inferior",
        "Distância do custo médio de cada método ao limite inferior do HiGHS, na Versão 3. "
        "Na \\textit{toy}, na I\\_50 e na I\\_100, o limite é o ótimo.",
        "fig:resultados-limite-inferior",
    )

    diferenca = grafico_grafos_vs_ga(instancias, por_instancia)
    tabela_resumo_v3()
    graficos_evolucao()

    # Números citados no texto
    print("\n== GA em relação ao GRASP com grafos (média, %)")
    print("  ", {i: round(d, 2) for i, d in zip(instancias, diferenca)})
    print("\n== Distância da média ao limite inferior (%), sem a toy")
    for metodo in METODOS_6:
        valores = [(s, i) for s, i in zip(series[metodo], instancias) if i != "toy"]
        print(f"  {metodo:22s} {min(valores)[0]:5.1f} ({min(valores)[1]}) .. "
              f"{max(valores)[0]:5.1f} ({max(valores)[1]})")
    print("\n== Por instância: menor média, melhor Best e distâncias ao limite inferior")
    for instancia in instancias:
        dados = por_instancia[instancia]
        lb = dados["inferior"]
        vence_media = min(dados["metodos"], key=lambda m: dados["metodos"][m][0])
        vence_best = min(dados["metodos"], key=lambda m: dados["metodos"][m][1])
        best = dados["metodos"][vence_best][1]
        print(f"  {instancia:7s} média: {vence_media:22s} best: {vence_best:22s} "
              f"best−LI {(best - lb) / lb * 100:5.1f}%  HiGHS−best {(dados['viavel'] - best) / dados['viavel'] * 100:5.1f}% "
              f"status {dados['status']}")
    print("\n== Diferença entre média e melhor custo ((AvgV − Best)/Best, %), sem a toy")
    for metodo in METODOS_6:
        valores = [
            (por_instancia[i]["metodos"][metodo][0] / por_instancia[i]["metodos"][metodo][1] - 1) * 100
            for i in instancias if i != "toy"
        ]
        print(f"  {metodo:22s} {min(valores):4.2f} .. {max(valores):4.2f}")
    print("\n== Solução do HiGHS igual ao melhor custo da gulosa")
    print("  ", [i for i in instancias if por_instancia[i]["status"] != "OTIMO"
                 and por_instancia[i]["viavel"] == por_instancia[i]["metodos"]["Gulosa"][1]])
    print("\n== Tempos do solver:", {i: tempos[i] for i in instancias})


if __name__ == "__main__":
    main()

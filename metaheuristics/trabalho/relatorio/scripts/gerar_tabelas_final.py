"""Gera as tabelas do artigo final (artigo_final_mh.tex), com os oito métodos.

Uso, a partir de relatorio/:  python3 scripts/gerar_tabelas_final.py

Fontes (em ../servidor/Test_Instance_MultiF/):
  resultados_multif_cpu_v3/resumo_multif.csv   seis métodos da Versão 3
  resultados_multif_cpu_pr/resumo_multif.csv   GRASP + PR com grafos e GA + PR
  plots_V3_scipy/comparativo_V3_scipy.csv      solução viável e limite inferior do HiGHS
  resultados_scipy/registro_execucao_scipy.md  tempos do HiGHS

Escreve:
  tables/final_resumo.tex       custo médio dos oito métodos e posto médio (corpo do texto)
  figures/final_melhoria_bini.pdf  redução média em relação ao BIni, com e sem PR (figura da Luciana)
  tables/final_resultados.tex   métricas das 10 rodadas, oito métodos, em duas tabelas
  tables/final_efeito_pr.tex    custo médio com e sem path-relinking
  tables/final_highs.tex        referência do HiGHS, com o melhor custo dos oito métodos

Também imprime os números citados no texto, para conferência.
"""

import csv
import math
from collections import defaultdict
from functools import lru_cache

from gerar_resultados import tempos_solver
from gerar_versoes import SERVIDOR, RAIZ, ler_comparativo, nome_instancia, numero_br, ordem_instancia

RESUMOS = [
    SERVIDOR / "resultados_multif_cpu_v3" / "resumo_multif.csv",
    SERVIDOR / "resultados_multif_cpu_pr" / "resumo_multif.csv",
]
# Nome no CSV -> rótulo na tabela, na ordem em que os métodos aparecem no artigo
METODOS = {
    "Gulosa": "Gulosa",
    "GRASP": "GRASP",
    "GRASP + SA": "GRASP + SA",
    "GRASP com grafos": "GRASP grafos",
    "GRASP + SA com grafos": "GRASP + SA grafos",
    "GRASP + PR com grafos": "GRASP + PR grafos",
    "GA": "GA",
    "GA + PR": "GA + PR",
}
PARTES = [
    ("\\textit{toy} a I\\_250", "tab:resultados", lambda n: ordem_instancia(n) <= 250),
    ("I\\_300 a I\\_1000", "tab:resultados-cont", lambda n: ordem_instancia(n) > 250),
]


def ler_resumo() -> dict[str, dict[str, dict[str, float]]]:
    """Métricas por instância e método, dos dois lotes."""
    resumo: dict[str, dict[str, dict[str, float]]] = defaultdict(dict)
    for caminho in RESUMOS:
        with caminho.open(encoding="utf-8") as arquivo:
            for linha in csv.DictReader(arquivo):
                valores = {k: float(v) for k, v in linha.items() if k not in ("Inst", "MH")}
                resumo[nome_instancia(linha["Inst"])][linha["MH"]] = valores
    for instancia, por_metodo in resumo.items():
        assert set(por_metodo) == set(METODOS), (instancia, sorted(por_metodo))
        for metodo, v in por_metodo.items():
            assert v["Rodadas"] == v["Viáveis"] == 10, (instancia, metodo)
    return dict(sorted(resumo.items(), key=lambda par: ordem_instancia(par[0])))


def nome_tex(instancia: str) -> str:
    return "\\textit{toy}" if instancia == "toy" else instancia.replace("_", "\\_")


def tabela_resultados(resumo) -> None:
    blocos = []
    for titulo, rotulo, filtro in PARTES:
        corpo = []
        for posicao, instancia in enumerate(i for i in resumo if filtro(i)):
            if posicao:
                corpo.append("\\midrule")
            por_metodo = resumo[instancia]
            menor_media = min(v["AvgV"] for v in por_metodo.values())
            menor_best = min(v["Best"] for v in por_metodo.values())
            for k, (metodo, rotulo_metodo) in enumerate(METODOS.items()):
                v = por_metodo[metodo]
                best = numero_br(v["Best"])
                media = numero_br(v["AvgV"], 1)
                if v["Best"] == menor_best:
                    best = f"\\textbf{{{best}}}"
                if v["AvgV"] == menor_media:
                    media = f"\\textbf{{{media}}}"
                corpo.append(
                    f"{nome_tex(instancia) if k == 0 else ''} & {rotulo_metodo} & "
                    f"{numero_br(v['BIni'])} & {best} & {numero_br(v['Gap'], 2)} & "
                    f"{numero_br(v['Max'])} & {media} & {numero_br(v['StdV'], 1)} & "
                    f"{numero_br(v['AvgT'], 1)} \\\\"
                )
        blocos += [
            "\\begin{table}[!htbp]",
            "\\centering",
            f"\\caption{{Métricas das 10 rodadas de cada método, {titulo}. "
            "Em negrito, o menor Best e o menor AvgV da instância.}",
            f"\\label{{{rotulo}}}",
            "\\scriptsize",
            "\\begin{tabular}{llrrrrrrr}",
            "\\toprule",
            "Instância & Método & BIni & Best & Gap (\\%) & Max & AvgV & StdV & AvgT (s) \\\\",
            "\\midrule",
            *corpo,
            "\\bottomrule",
            "\\end{tabular}",
            "\\end{table}",
            "",
        ]
    (RAIZ / "tables" / "final_resultados.tex").write_text("\n".join(blocos), encoding="utf-8")
    print("tables/final_resultados.tex")


def variacao(com: float, sem: float) -> float:
    return (com - sem) / sem * 100


def tabela_efeito_pr(resumo) -> None:
    corpo = []
    for instancia, m in resumo.items():
        g, gp = m["GRASP com grafos"]["AvgV"], m["GRASP + PR com grafos"]["AvgV"]
        a, ap = m["GA"]["AvgV"], m["GA + PR"]["AvgV"]
        corpo.append(
            f"{nome_tex(instancia)} & {numero_br(g, 1)} & {numero_br(gp, 1)} & "
            f"{numero_br(variacao(gp, g), 1)} & {numero_br(a, 1)} & {numero_br(ap, 1)} & "
            f"{numero_br(variacao(ap, a), 1)} \\\\"
        )
    tabela = [
        "\\begin{table}[!htbp]",
        "\\centering",
        "\\caption{Custo médio das 10 rodadas sem e com \\textit{path-relinking} (PR). "
        "A variação é a diferença entre as médias com e sem PR, em porcentagem da média "
        "sem PR; valores negativos indicam que o PR reduziu o custo.}",
        "\\label{tab:efeito-pr}",
        "\\footnotesize",
        "\\begin{tabular}{lrrrrrr}",
        "\\toprule",
        " & \\multicolumn{3}{c}{GRASP com grafos} & \\multicolumn{3}{c}{GA} \\\\",
        "\\cmidrule(lr){2-4} \\cmidrule(lr){5-7}",
        "Instância & sem PR & com PR & Variação (\\%) & sem PR & com PR & Variação (\\%) \\\\",
        "\\midrule",
        *corpo,
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ]
    (RAIZ / "tables" / "final_efeito_pr.tex").write_text("\n".join(tabela), encoding="utf-8")
    print("tables/final_efeito_pr.tex")


def ler_highs() -> dict[str, dict]:
    highs = {}
    for linha in ler_comparativo():
        highs[linha["Inst"]] = {
            "otimo": linha["Status_SciPy"] == "OTIMO",
            "viavel": float(linha["Viavel_SciPy"]),
            "inferior": float(linha["LimiteInferior_SciPy"]),
        }
    return highs


def tabela_highs(resumo, highs) -> None:
    tempos = tempos_solver()
    corpo = []
    for instancia, m in resumo.items():
        h = highs[instancia]
        melhor = min(v["Best"] for v in m.values())
        distancia = (melhor - h["inferior"]) / h["inferior"] * 100
        tempo = tempos[instancia]
        corpo.append(
            f"{nome_tex(instancia)} & {'ótimo' if h['otimo'] else 'limite de tempo'} & "
            f"{numero_br(h['viavel'])} & {numero_br(h['inferior'])} & {numero_br(melhor)} & "
            f"{numero_br(distancia, 1)} & {numero_br(tempo, 1 if tempo < 100 else 0)} \\\\"
        )
    tabela = [
        "\\begin{table}[!htbp]",
        "\\centering",
        "\\caption{Referência obtida com o HiGHS. Melhor é o menor custo encontrado pelos "
        "oito métodos, e Distância é a diferença entre esse custo e o limite inferior, em "
        "porcentagem do limite.}",
        "\\label{tab:highs}",
        "\\footnotesize",
        "\\begin{tabular}{llrrrrr}",
        "\\toprule",
        " & & Solução & Limite & & Distância & Tempo \\\\",
        "Instância & Situação & viável & inferior & Melhor & (\\%) & (s) \\\\",
        "\\midrule",
        *corpo,
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ]
    (RAIZ / "tables" / "final_highs.tex").write_text("\n".join(tabela), encoding="utf-8")
    print("tables/final_highs.tex")


def faixa(valores) -> str:
    return f"{min(valores):6.2f} .. {max(valores):6.2f}"


def imprimir_numeros(resumo, highs) -> None:
    grandes = [i for i in resumo if i != "toy"]
    print("\n== Menor custo médio e menor Best por instância")
    for i in resumo:
        m = resumo[i]
        media = min(m, key=lambda k: m[k]["AvgV"])
        best = min(v["Best"] for v in m.values())
        vencedores = [k for k in m if m[k]["Best"] == best]
        print(f"  {i:7s} média: {media:24s} best: {', '.join(vencedores)}")

    print("\n== Distância da média ao limite inferior (%), sem a toy")
    for metodo in METODOS:
        d = [(resumo[i][metodo]["AvgV"] - highs[i]["inferior"]) / highs[i]["inferior"] * 100
             for i in grandes]
        print(f"  {metodo:24s} {faixa(d)}")

    print("\n== Melhor dos oito em relação ao HiGHS, sem prova de ótimo")
    sem_prova = [i for i in grandes if not highs[i]["otimo"]]
    reducao = [(highs[i]["viavel"] - min(v["Best"] for v in resumo[i].values()))
               / highs[i]["viavel"] * 100 for i in sem_prova]
    print(f"  melhor abaixo da solução viável do HiGHS (%): {faixa(reducao)}")
    for i in grandes:
        if highs[i]["otimo"]:
            best = min(v["Best"] for v in resumo[i].values())
            print(f"  {i}: melhor {best:.0f}, ótimo {highs[i]['inferior']:.0f}, "
                  f"{(best / highs[i]['inferior'] - 1) * 100:.2f}% acima")

    print("\n== Efeito do PR no custo médio (%), sem a toy")
    for base, com in (("GRASP com grafos", "GRASP + PR com grafos"), ("GA", "GA + PR")):
        v = [variacao(resumo[i][com]["AvgV"], resumo[i][base]["AvgV"]) for i in grandes]
        print(f"  {com:24s} {faixa(v)}")

    print("\n== GA e GA + PR em relação ao GRASP + PR com grafos (média, %)")
    for metodo in ("GA", "GA + PR", "GRASP com grafos"):
        v = {i: round(variacao(resumo[i][metodo]["AvgV"], resumo[i]["GRASP + PR com grafos"]["AvgV"]), 1)
             for i in grandes}
        print(f"  {metodo:18s} {v}")

    print("\n== GRASP com grafos em relação ao GRASP matricial (média, %)")
    v = [variacao(resumo[i]["GRASP com grafos"]["AvgV"], resumo[i]["GRASP"]["AvgV"]) for i in grandes]
    print(f"  {faixa(v)}")
    print("== SA: com grafos (+SA × sem) e matricial (+SA × sem), média %")
    v = [variacao(resumo[i]["GRASP + SA com grafos"]["AvgV"], resumo[i]["GRASP com grafos"]["AvgV"]) for i in grandes]
    w = [variacao(resumo[i]["GRASP + SA"]["AvgV"], resumo[i]["GRASP"]["AvgV"]) for i in grandes]
    print(f"  grafos {faixa(v)}   matricial {faixa(w)}  (matricial pior em {sum(x > 0 for x in w)} de {len(w)})")

    print("\n== Gap (%) por método, sem a toy")
    for metodo in METODOS:
        print(f"  {metodo:24s} {faixa([resumo[i][metodo]['Gap'] for i in grandes])}")
    print("\n== Std em porcentagem da média, máximo por método")
    for metodo in METODOS:
        print(f"  {metodo:24s} {max(resumo[i][metodo]['StdV'] / resumo[i][metodo]['AvgV'] * 100 for i in grandes):.2f}")

    print("\n== Gap médio, sem a toy")
    for metodo in ("GRASP + PR com grafos", "GA + PR", "GRASP com grafos", "GA"):
        g = [resumo[i][metodo]["Gap"] for i in grandes]
        print(f"  {metodo:24s} {sum(g) / len(g):.2f}")


RODADAS = [caminho.parent / "rodadas_multif.csv" for caminho in RESUMOS]


def ler_rodadas() -> dict[tuple[str, str], list[dict[str, str]]]:
    """Linhas de cada rodada, por (instância, método), dos dois lotes."""
    rodadas: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for caminho in RODADAS:
        with caminho.open(encoding="utf-8") as arquivo:
            for linha in csv.DictReader(arquivo):
                rodadas[(nome_instancia(linha["Inst"]), linha["MH"])].append(linha)
    return rodadas


def media(rodadas, campo: str) -> float:
    return sum(float(r[campo]) for r in rodadas) / len(rodadas)


def tabela_avaliacoes(resumo, rodadas) -> None:
    """Média de soluções avaliadas por rodada; no GA, também as gerações."""
    corpo = []
    for instancia in resumo:
        valores = [numero_br(media(rodadas[(instancia, m)], "Avaliacoes")) for m in METODOS]
        geracoes = numero_br(media(rodadas[(instancia, "GA")], "Geracoes"))
        corpo.append(f"{nome_tex(instancia)} & " + " & ".join(valores) + f" & {geracoes} \\\\")
    cabecalho = " & ".join(
        f"\\rotatebox{{90}}{{{rotulo}}}" for rotulo in [*METODOS.values(), "Gerações do GA"]
    )
    tabela = [
        "\\begin{table}[!htbp]",
        "\\centering",
        "\\caption{Média, nas 10 rodadas, do número de soluções avaliadas por rodada e, na "
        "última coluna, do número de gerações do GA. Os seis primeiros métodos e o GA são do "
        "lote da Versão 3; o GRASP + PR com grafos e o GA + PR, do lote com PR.}",
        "\\label{tab:avaliacoes}",
        "\\scriptsize",
        "\\setlength{\\tabcolsep}{3pt}",
        "\\begin{tabular}{lrrrrrrrrr}",
        "\\toprule",
        f"Instância & {cabecalho} \\\\",
        "\\midrule",
        *corpo,
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ]
    (RAIZ / "tables" / "final_avaliacoes.tex").write_text("\n".join(tabela), encoding="utf-8")
    print("tables/final_avaliacoes.tex")


def imprimir_comportamento(resumo, highs, rodadas) -> None:
    grandes = [i for i in resumo if i != "toy"]

    print("\n== Avaliações por rodada: razão lote PR / Versão 3")
    for com, sem in (("GRASP + PR com grafos", "GRASP com grafos"), ("GA + PR", "GA")):
        razoes = [media(rodadas[(i, com)], "Avaliacoes") / media(rodadas[(i, sem)], "Avaliacoes")
                  for i in grandes]
        print(f"  {com:24s} {faixa(razoes)}")
    print("== Avaliações por segundo, I_50 e I_1000")
    for metodo in METODOS:
        print(f"  {metodo:24s}", [round(media(rodadas[(i, metodo)], "Avaliacoes") / float(rodadas[(i, metodo)][0]["Limite_s"]), 1)
                                  for i in ("I_50", "I_1000")])

    print("\n== GA: gerações, fração por fase e fase da melhor solução")
    for i in grandes:
        r = rodadas[(i, "GA")]
        total = media(r, "Geracoes")
        fases = [media(r, c) / total * 100 for c in
                 ("GeracoesExploracao", "GeracoesTransicao", "GeracoesIntensificacao")]
        contagem = defaultdict(int)
        for linha in r:
            contagem[linha["FaseBest"]] += 1
        print(f"  {i:7s} gerações {total:8.0f}  fases % {[round(f) for f in fases]}  "
              f"melhor por fase {dict(contagem)}")
    print("== GA: custo fixo na melhor solução (% do custo) e facilidades abertas")
    for i in grandes:
        r = rodadas[(i, "GA")]
        fixo = sum(float(x["FixoBest"]) / (float(x["FixoBest"]) + float(x["TransporteBest"]))
                   for x in r) / len(r) * 100
        abertas = media(r, "AbertasBest")
        print(f"  {i:7s} fixo {fixo:5.1f}%  abertas {abertas:6.1f} ({abertas / int(i[2:]) * 100:4.1f}% de |J|)")

    print("\n== Fechamento ou troca: propostas viáveis aceitas (% das propostas)")
    for metodo in ("GRASP", "GRASP + SA", "GRASP com grafos", "GRASP + SA com grafos"):
        viaveis, aceitas = [], []
        for i in grandes:
            r = rodadas[(i, metodo)]
            p = sum(float(x["AberturaPropostas"]) for x in r)
            viaveis.append(sum(float(x["AberturaViaveis"]) for x in r) / p * 100)
            aceitas.append(sum(float(x["AberturaAceitas"]) for x in r) / p * 100)
        print(f"  {metodo:24s} viáveis {faixa(viaveis)}  aceitas {faixa(aceitas)}  "
              f"(I_50 {aceitas[0]:.1f}, I_1000 {aceitas[-1]:.1f})")

    print("\n== Gulosa com Std nulo (mesmo custo nas 10 sementes)")
    print("  ", [i for i in grandes if resumo[i]["Gulosa"]["StdV"] == 0])
    print("== HiGHS: solução viável igual ao Best da gulosa, sem prova de ótimo")
    print("  ", [i for i in grandes if not highs[i]["otimo"]
                 and highs[i]["viavel"] == resumo[i]["Gulosa"]["Best"]])
    print("== HiGHS: solução viável acima do melhor dos oito (% do melhor), sem prova")
    acima = [(highs[i]["viavel"] / min(v["Best"] for v in resumo[i].values()) - 1) * 100
             for i in grandes if not highs[i]["otimo"]]
    print(f"   {faixa(acima)}")
    print("== Tamanho do modelo: |I||J| variáveis x (e z) e |P||J| restrições de conflito")
    print("== Tempo somado das rodadas (h)")
    for caminho in RODADAS:
        with caminho.open(encoding="utf-8") as arquivo:
            total = sum(float(linha["Tempo_s"]) for linha in csv.DictReader(arquivo))
        print(f"   {caminho.parent.name}: {total:,.1f} s = {total / 3600:.1f} h")


def _postos(valores: list[float]) -> list[float]:
    """Postos de 1 a n, com a média dos postos nos empates."""
    ordem = sorted(range(len(valores)), key=lambda k: valores[k])
    postos = [0.0] * len(valores)
    inicio = 0
    while inicio < len(ordem):
        fim = inicio
        while fim + 1 < len(ordem) and valores[ordem[fim + 1]] == valores[ordem[inicio]]:
            fim += 1
        for k in range(inicio, fim + 1):
            postos[ordem[k]] = (inicio + fim) / 2 + 1
        inicio = fim + 1
    return postos


@lru_cache(maxsize=None)
def _arranjos(n: int, m: int, u: int) -> int:
    """Arranjos de n valores de uma amostra e m da outra com estatística U = u."""
    if u < 0:
        return 0
    if n == 0 or m == 0:
        return 1 if u == 0 else 0
    return _arranjos(n - 1, m, u - m) + _arranjos(n, m - 1, u)


def mann_whitney(a: list[float], b: list[float]) -> float:
    """Valor-p bilateral do teste de Mann-Whitney.

    Sem empates, usa a distribuição exata de U; com empates, a aproximação
    normal com correção de continuidade e de empates.
    """
    n, m = len(a), len(b)
    juntos = [*a, *b]
    u = sum(_postos(juntos)[:n]) - n * (n + 1) / 2
    u = min(u, n * m - u)
    if len(set(juntos)) == n + m:
        cauda = sum(_arranjos(n, m, k) for k in range(int(u) + 1))
        return min(1.0, 2 * cauda / math.comb(n + m, n))
    total = n + m
    empates = defaultdict(int)
    for valor in juntos:
        empates[valor] += 1
    correcao = sum(c**3 - c for c in empates.values()) / (total * (total - 1))
    sigma = math.sqrt(n * m / 12 * ((total + 1) - correcao))
    if sigma == 0:
        return 1.0
    z = max((n * m / 2 - u - 0.5) / sigma, 0.0)
    return min(1.0, math.erfc(z / math.sqrt(2)))


COMPARACOES = [
    ("GA", "GRASP + PR com grafos", ("GA $\\times$", "GRASP + PR grafos")),
    ("GRASP + PR com grafos", "GRASP com grafos", ("GRASP grafos", "com $\\times$ sem PR")),
    ("GA + PR", "GA", ("GA", "com $\\times$ sem PR")),
    ("GRASP com grafos", "GRASP", ("GRASP", "grafos $\\times$ matricial")),
    ("GRASP + SA", "GRASP", ("GRASP", "com $\\times$ sem SA")),
    ("GRASP + SA com grafos", "GRASP com grafos", ("GRASP grafos", "com $\\times$ sem SA")),
]


def tabela_testes(resumo, rodadas) -> None:
    """Valores-p do teste de Mann-Whitney entre pares de métodos, por instância."""
    grandes = [i for i in resumo if i != "toy"]
    corpo = []
    significativos = defaultdict(int)
    for instancia in grandes:
        celulas = []
        for a, b, _ in COMPARACOES:
            p = mann_whitney([float(r["Best"]) for r in rodadas[(instancia, a)]],
                             [float(r["Best"]) for r in rodadas[(instancia, b)]])
            texto = "$<$0,001" if p < 0.001 else numero_br(p, 3)
            if p < 0.05:
                significativos[a, b] += 1
            else:
                texto = f"\\textbf{{{texto}}}"
            celulas.append(texto)
        corpo.append(f"{nome_tex(instancia)} & " + " & ".join(celulas) + " \\\\")
    cabecalho = " & ".join(
        "\\begin{tabular}[b]{@{}c@{}}" + linha1 + "\\\\" + linha2 + "\\end{tabular}"
        for _, _, (linha1, linha2) in COMPARACOES
    )
    tabela = [
        "\\begin{table}[!htbp]",
        "\\centering",
        "\\caption{Valores-p bilaterais do teste de Mann-Whitney entre os custos finais das "
        "10 rodadas de dois métodos, por instância. Em negrito, os valores-p de pelo menos 0,05.}",
        "\\label{tab:testes}",
        "\\scriptsize",
        "\\setlength{\\tabcolsep}{4pt}",
        "\\begin{tabular}{lcccccc}",
        "\\toprule",
        f"Instância & {cabecalho} \\\\",
        "\\midrule",
        *corpo,
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ]
    (RAIZ / "tables" / "final_testes.tex").write_text("\n".join(tabela), encoding="utf-8")
    print("tables/final_testes.tex")
    print("\n== Comparações significativas a 5% (de 13 instâncias)")
    for a, b, _ in COMPARACOES:
        print(f"  {a + ' x ' + b:48s} {significativos[a, b]}")

    print("\n== Construção: BIni do GRASP com grafos em relação ao BIni do GRASP (%)")
    print("  ", {i: round(variacao(resumo[i]["GRASP com grafos"]["BIni"], resumo[i]["GRASP"]["BIni"]), 1)
                 for i in grandes})
    print("== (Max − Best)/Best (%), por método")
    for metodo in METODOS:
        print(f"  {metodo:24s} {faixa([variacao(resumo[i][metodo]['Max'], resumo[i][metodo]['Best']) for i in grandes])}")


CABECALHOS_RESUMO = {
    "Gulosa": "Gulosa",
    "GRASP": "GRASP",
    "GRASP + SA": "GRASP\\\\+ SA",
    "GRASP com grafos": "GRASP\\\\grafos",
    "GRASP + SA com grafos": "GRASP + SA\\\\grafos",
    "GRASP + PR com grafos": "GRASP + PR\\\\grafos",
    "GA": "GA",
    "GA + PR": "GA + PR",
}


def tabela_resumo(resumo) -> None:
    """Custo médio dos oito métodos por instância e posto médio, para o corpo do texto."""
    metodos = list(METODOS)
    corpo = []
    postos = defaultdict(list)
    for instancia, por_metodo in resumo.items():
        medias = [por_metodo[m]["AvgV"] for m in metodos]
        menor = min(medias)
        celulas = [
            f"\\textbf{{{numero_br(v)}}}" if v == menor else numero_br(v) for v in medias
        ]
        corpo.append(f"{nome_tex(instancia)} & " + " & ".join(celulas) + " \\\\")
        if instancia != "toy":
            for metodo, posto in zip(metodos, _postos(medias)):
                postos[metodo].append(posto)
    linha_postos = " & ".join(
        numero_br(sum(postos[m]) / len(postos[m]), 2) for m in metodos
    )
    cabecalho = " & ".join(
        f"\\begin{{tabular}}[b]{{@{{}}c@{{}}}}{CABECALHOS_RESUMO[m]}\\end{{tabular}}"
        for m in metodos
    )
    linhas = [
        "\\begin{table}[!htbp]",
        "\\centering",
        "\\caption{Custo médio (AvgV) das 10 rodadas de cada método. Em negrito, o menor "
        "custo médio da instância. Na última linha, o posto médio de cada método nas 13 "
        "instâncias da I\\_50 à I\\_1000, ordenando os oito pelo custo médio, com posto 1 "
        "para o menor.}",
        "\\label{tab:resumo}",
        "\\footnotesize",
        "\\setlength{\\tabcolsep}{4pt}",
        "\\begin{tabular}{lrrrrrrrr}",
        "\\toprule",
        f"Instância & {cabecalho} \\\\",
        "\\midrule",
        *corpo,
        "\\midrule",
        f"Posto médio & {linha_postos} \\\\",
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
    ]
    (RAIZ / "tables" / "final_resumo.tex").write_text("\n".join(linhas), encoding="utf-8")
    print("tables/final_resumo.tex")


# Figura do artigo da Luciana (figura_resultados_comparacaoFINAL.png), refeita
# com os nossos dados: azul para o GRASP com grafos, vermelho para o GA;
# tracejado sem PR e contínuo com PR. Cores validadas pelo validador de
# paleta (CVD e contraste) no fundo branco.
SERIES_FIGURA = [
    ("GRASP com grafos", "GRASP_grafos sem PR", "#2f6db5", "--", "s"),
    ("GRASP + PR com grafos", "GRASP_grafos + PR", "#2f6db5", "-", "o"),
    ("GA", "GA sem PR", "#b8232f", "--", "^"),
    ("GA + PR", "GA + PR", "#b8232f", "-", "D"),
]


def figura_melhoria(resumo) -> None:
    """Redução média do AvgV em relação ao BIni de cada método, com barras de +-StdV.

    É a métrica da figura do artigo da Luciana. Como o BIni é a melhor
    construção do próprio método, ela mede quanto a busca melhora a
    construção, e não compara a qualidade entre métodos.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    instancias = [i for i in resumo if i != "toy"]
    tamanhos = [ordem_instancia(i) for i in instancias]
    plt.rcParams.update({"font.size": 8, "axes.edgecolor": "#8a8a8a"})
    fig, eixo = plt.subplots(figsize=(6.3, 3.4))
    for metodo, rotulo, cor, traco, marcador in SERIES_FIGURA:
        reducoes, barras = [], []
        for instancia in instancias:
            v = resumo[instancia][metodo]
            reducoes.append(100 * (v["BIni"] - v["AvgV"]) / v["BIni"])
            barras.append(100 * v["StdV"] / v["BIni"])
        eixo.errorbar(
            tamanhos, reducoes, yerr=barras, label=rotulo, color=cor, linestyle=traco,
            marker=marcador, markersize=4.5, linewidth=1.5, elinewidth=0.8, capsize=2.5,
        )
    eixo.axhline(0, color="#8a8a8a", linewidth=0.8, linestyle="--", zorder=0)
    eixo.text(1010, 0.3, "Gulosa = 0%", ha="right", va="bottom", fontsize=6.5, color="#4a4a4a")
    eixo.set_xticks(tamanhos)
    eixo.set_xticklabels([str(t) for t in tamanhos], fontsize=7)
    eixo.set_xlim(45, 1005)
    eixo.set_ylim(0, 18)
    eixo.set_yticks(range(0, 19, 3))
    eixo.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    eixo.set_xlabel("Número de facilidades da instância")
    eixo.set_ylabel("Redução média em relação a BIni (%),\ncom barras de +/- StdV", fontsize=7.5)
    eixo.grid(True, color="#e6e6e6", linewidth=0.6)
    eixo.set_axisbelow(True)
    eixo.spines["top"].set_visible(False)
    eixo.spines["right"].set_visible(False)
    eixo.tick_params(colors="#4a4a4a", length=3)
    eixo.set_title("Melhoria média em relação à construção gulosa", fontsize=8.5, fontweight="bold", pad=4)
    fig.suptitle("Resultados médios e variabilidade", fontsize=10.5, fontweight="bold", y=0.985)
    fig.legend(
        *eixo.get_legend_handles_labels(), ncol=4, loc="upper center",
        bbox_to_anchor=(0.5, 0.925), frameon=False, fontsize=7.5, handlelength=2.6,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.895))
    destino = RAIZ / "figures" / "final_melhoria_bini.pdf"
    fig.savefig(destino)
    plt.close(fig)
    print("figures/final_melhoria_bini.pdf")


def main() -> None:
    resumo = ler_resumo()
    highs = ler_highs()
    rodadas = ler_rodadas()
    tabela_resumo(resumo)
    figura_melhoria(resumo)
    tabela_testes(resumo, rodadas)
    tabela_resultados(resumo)
    tabela_efeito_pr(resumo)
    tabela_highs(resumo, highs)
    tabela_avaliacoes(resumo, rodadas)
    imprimir_numeros(resumo, highs)
    imprimir_comportamento(resumo, highs, rodadas)


if __name__ == "__main__":
    main()

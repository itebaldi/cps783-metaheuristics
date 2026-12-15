# Plano: juntar o artigo final e o artigo resumido

## Fontes

| Documento | Arquivo | O que tem |
|---|---|---|
| **Final** | `Metaheuristica_artigoFINAL.pdf` (20 p., **sem .tex no repositório**) | 2 métodos com PR (GRASP + PR com grafos, GA + PR), 280 rodadas, formulação completa (1)–(9), RCL, decodificação, PR. Pseudocódigos 1–4 no Apêndice A |
| **Resumido** | `relatorio/artigo_resumido_mh.tex` (17 p., modelo SBPO) | 6 métodos da V3 (Gulosa, GRASP, GRASP + SA, GRASP com grafos, GRASP + SA com grafos, GA), Versões 0–3, referência HiGHS, 840 rodadas |
| Fluxogramas | `outputs/fluxos_slides/fluxo_grasp.pdf`, `fluxo_ga.pdf` | Já marcam V1/V2/V3/PR e as variantes matriz/grafos/SA/PR |
| Dados | `servidor/.../resultados_multif_cpu_v3/` + `resultados_multif_cpu_pr/` | 8 métodos × 14 instâncias × 10 sementes (mesmas sementes 42…909) = **1.120 rodadas** |

## O que vem de cada um

- **Do final:** a estrutura de seções, o texto dos métodos e as fórmulas (modelo (1)–(9), $\rho_{ij}$, RCL, $x_{ij}=\min\{d_i,r_j\}$, distâncias do PR), a seção de Path-Relinking e os agradecimentos.
- **Do resumido:** as **variações** (Gulosa com reinícios, GRASP matricial, critério SA, grafos com e sem SA) e as **versões** (V0 → V3, e o lote PR como última etapa). Também o protocolo, a referência HiGHS e as métricas, só o texto. **Nenhuma imagem do resumido.**
- **Novo:** pseudocódigos, tabelas e os dois fluxogramas vão para o **anexo**. Os parâmetros principais ficam explícitos no texto de cada método.
- **Imagens:** só os dois fluxogramas. Nenhum gráfico de resultado, nem do resumido, nem do final, nem dos `plots_PR`.

## Estrutura proposta e orçamento de texto

Meta: corpo ≤ 15 páginas, sem contar referências e anexos. O final rende cerca de 630 palavras por página no layout dele; o orçamento abaixo dá aproximadamente 6.300 palavras + o modelo, sem figuras no corpo, o que deixa folga.

| # | Seção | Origem | Final hoje | Meta | O que muda |
|---|---|---|---|---|---|
| – | Resumo | final, reescrito | 207 | ≤ 150 | 8 métodos, 1.120 rodadas, resultado principal (ver "Correções") |
| 1 | Introdução | final, cortado | 852 | ~350 | 3 parágrafos: problema e incompatibilidades, motivação, objetivo e contribuições. Sai a explicação de GRASP/GA/PR, que já está nas Seções 5–7 |
| 2 | Revisão bibliográfica | final + resumido | 954 | ~350 | Maia et al., Ceschia e Schaerf, uma frase por base (GRASP, SA, GA, PR, fluxo de custo mínimo). Saem os parágrafos "No projeto…" (repetem os métodos), o resumo final e "A contribuição não consiste em…" |
| 3 | Formulação matemática | final | 393 | ~330 | Modelo (1)–(9) igual, na notação unificada (ver "Decisões"). Uma frase ligando o modelo ao HiGHS |
| 4 | Heurísticas construtivas | final + resumido | 910 | ~650 | 4.1 Construção base (candidatas $J_i$, $q=\min\{d_i,r_j\}$, viabilidade em 2 frases; a 4.3 do final entra aqui). **4.2 Gulosa com reinícios (nova, do resumido)**. 4.3 Construção do GRASP com RCL (fórmulas do final). A decodificação do GA sai daqui: o final a descreve duas vezes (4.2 e 6.3) |
| 5 | Metaheurística ponto a ponto | final + resumido | 1.000 | ~1.050 | **5.1 GRASP matricial (novo):** transferência/troca, 120 passos. 5.2 Representação por ligações e rede de fluxo (final). 5.3 Configuração inicial (final). 5.4 Vizinhança (final + probabilidades). **5.5 Aceitação: GRASP × SA (novo)** |
| 6 | Metaheurística populacional | final | 1.020 | ~800 | Junta a decodificação (6.3) e a 4.2. **Parâmetros por fase explícitos** (ver abaixo) |
| 7 | Path-Relinking | final | 820 | ~650 | Texto do final com os parâmetros nomeados. Sai a repetição do último parágrafo da 7.2 |
| 8 | Resultados computacionais | final + resumido, reescrito | 1.080 | ~1.550 | 8.1 Instâncias e protocolo. 8.2 Referência HiGHS (curta). 8.3 Métricas. **8.4 Evolução entre versões (nova).** 8.5 Análise dos 8 métodos, só em texto, citando as tabelas do anexo |
| 9 | Conclusões | final, cortado e corrigido | 641 | ~400 | Ajustar ao resultado com 8 métodos |
| – | Agradecimentos, Referências | final | | | Juntar as `.bib`: final (6 refs) + resumido (Kirkpatrick, HiGHS, SciPy) |

### 8.4 Evolução entre versões (texto, sem figuras)

Um único bloco em vez dos parágrafos "Evolução entre versões" espalhados pelo resumido. Assim as Seções 4–7 ficam com o texto do final, sem interrupções.

- **V0:** Colab, só *toy*, parada após 400 avaliações.
- **V1:** parada por tempo; o GRASP fica muito acima da gulosa (≈1,2 mi na I_1000) e expõe a má calibração.
- **V2:** nova nota $c_{ij}+f_j/C_j$, $\alpha$ de 0,35 para 0,05, $\tau=5\%$ (o $T_0=100$ fica nos grafos).
- **V3:** fechar ou trocar facilidade; novo GA (favoritas, decodificação pela nota do GRASP, 3 fases); GRASP com grafos sem SA.
- **PR (lote final):** GRASP + PR com grafos e GA + PR.

Os números de cada versão vão para as tabelas do anexo (`tables/versao_0..3.tex`, que já existem).

### Figuras: só os fluxogramas

O corpo não tem figuras; a Figura 1 do final sai. As únicas imagens do artigo são os dois fluxogramas do Anexo A. A 8.5 cita os números no texto: quem vence por faixa de tamanho e a variação do PR por método. As tabelas C.2 e C.3 do anexo trazem os valores completos.

## Parâmetros explícitos no texto

Cada valor aparece na seção do método, e a tabela completa fica no anexo (`tables/parametros.tex` + colunas de PR). Os valores de GA, GRASP com grafos e PR foram conferidos em `Trabalho_MH_MultiF_PR.py`. Os do GRASP matricial e do SA (120 passos, $\tau$, $T_0$, $\beta$) vêm de `tables/parametros.tex` (V3) e ainda precisam ser conferidos no código da V3.

- **Gulosa:** ruído U[0, 30] no custo de transporte; no primeiro 1/3 do tempo, só as facilidades de menor $f_j/C_j$ até cobrir a demanda.
- **GRASP (matricial e grafos):** $\alpha=0{,}05$ (construção e ampliação de ligações); 120 passos (matricial) / 80 (grafos); fechar ou trocar com chance 0,25, sorteando 4 abertas / 8 fechadas; nos grafos, incluir 3/5, remover 1/5, esvaziar 1/5.
- **SA:** matricial $T=\tau\cdot$custo, $\tau=0{,}05$; grafos $T_0=100$; $\beta=0{,}97$ por passo.
- **GA:** $N=32$, bônus da favorita $b=4$, favoritas iniciais entre as 12 melhores (75% pela nota, 25% pelo transporte), estagnação de 25 gerações → +8 p.p. de imigrantes (máx. 30%, fora da última fase). **Por fase:**

| | Exploração | Transição | Intensificação |
|---|---|---|---|
| Fim (fração do tempo) | 0,35 | 0,75 | 1,00 |
| Torneio $k$ | 2 | 3 | 5 |
| Taxa de imigrantes | 0,22 | 0,10 | 0,03 |
| Mutação da ordem | 0,55 | 0,35 | 0,20 |
| Mutação das favoritas | 0,85 | 0,70 | 0,55 |
| Janela de sorteio das favoritas | 12 | 8 | 4 |
| Máx. de clientes com favorita mutada | 12 | 6 | 2 |

  Proposta: manter **esta tabela pequena no corpo da Seção 6**, como exceção à regra "tabelas no anexo", porque é exatamente o exemplo que você pediu. Se preferir, vira uma frase por fase.
- **PR:** elite de 10, distância mínima 2, até 20 passos, amostra de 8 movimentos por passo; no GA, reconexão a cada 20 gerações, oferecendo até 3 indivíduos por geração à elite.

## Anexos

- **A. Fluxogramas:** `fluxo_grasp.pdf` (GRASP, SA, grafos, PR) e `fluxo_ga.pdf` (GA, GA + PR), um por página em paisagem. Na largura do texto, as letras ficariam com uns 4 pt. A legenda explica as marcas V1/V2/V3/PR, que ligam os fluxogramas à Seção 8.4.
- **B. Pseudocódigos:** usar os de `relatorio/algorithms/` (mais detalhados que os do final e já na mesma notação), com estes acréscimos:
  - `grasp_sa_grafos.tex`: ganha o bloco de PR (elite, guia, religar, nova busca local);
  - `ga.tex`: ganha o bloco de PR a cada 20 gerações;
  - **novo** `path_relinking.tex`: a partir do Algoritmo 4 do final.
- **C. Tabelas:** C.1 parâmetros (V3 + PR); C.2 resultados completos dos **8 métodos** (BIni, Best, Gap, Max, Avg, Std, AvgT), gerados por `relatorio/scripts/gerar_resultados.py` estendido para ler os dois CSVs e substituir a Tabela 1 do final e a `resumo_v3`; C.3 efeito do PR: variação % do custo médio por instância (GRASP + PR × GRASP com grafos; GA + PR × GA), no lugar do gráfico; C.4 referência HiGHS; C.5 resultados por versão (V0–V3).

## Correções no texto do final

1. **"700 rodadas … oito processos"**: o lote PR tem 280 rodadas, e com a V3 o total é 1.120 (840 + 280). Não encontrei o número de processos do lote PR (a V3 usou 10); é preciso confirmar.
2. **"As informações individuais de cada semente … na Tabela 1"**: a Tabela 1 é agregada. Ou tiro a frase, ou ponho uma tabela por semente no anexo.
3. **Conclusão principal muda com 8 métodos.** Pelo custo médio, o **GA (sem PR) vence da I_50 à I_300** (6 instâncias) e o **GRASP + PR com grafos vence da I_400 à I_1000** (7). O "melhor Best em 12 das 13" do final só vale contra o GA + PR.
4. **"O GA … competitivo, especialmente nas instâncias de maior tamanho"**: os dados mostram o contrário. O GA é melhor nas pequenas e se afasta do melhor com o tamanho (2,8% na I_400 → 9,5% na I_1000).
5. **Comparar Gap entre métodos** (I_1000: 4,44% × 4,61%): o Gap é medido contra o BIni do próprio método e não mede qualidade entre métodos. Vou reescrever essa comparação.
6. **PR:** ajuda o GRASP com grafos (−0,5% a −1,8% no custo médio) e piora o GA (+1,3% a +5,2%). O final já diz isso, e agora fica com números.
7. **Notação inconsistente no próprio final:** $G=(C,E)$ na Seção 3 e $G=(V,E)$ na 5.1. Também $C_i$ (candidatas) colide com $C_j$ (capacidade) na notação unificada; as candidatas passam a $J_i$.
8. Os lotes V3 e PR rodaram em momentos diferentes (mesmas sementes, mesmo limite de tempo, mesmo servidor). Isso fica dito no protocolo.

## Decisões (respondidas)

1. **Modelo LaTeX:** SBPO.
2. **Notação:** a do resumido ($I, J, P, C_j, A_j, G_c$). As fórmulas do final foram reescritas: $F\to J$, $C\to I$, $u_j\to C_j$, $E\to P$, $L_j\to A_j$, e as candidatas $C_i\to J_i$.
3. **Fonte do final:** está no Overleaf, que exige login. O texto foi transcrito do PDF. Falta conferir as fórmulas e a `.bib` contra o zip do Overleaf, quando ele estiver no repositório.
4. **HiGHS:** mantido, curto (Seção 8.2 + tabela no anexo).
5. **Imagens do resumido:** a proibição valia para os diagramas. Mesmo assim, o artigo segue a instrução posterior: só os fluxogramas.
6. **Título e autores:** os do final (Isadora, Luciana).

## Estado

A versão de ~15 páginas foi enxugada a pedido: os Resultados ficaram curtos, na linha do PDF da Luciana, e o corpo voltou a ~10,5 páginas. `relatorio/artigo_final_mh.tex` compila sem erros, e o PDF tem 25 páginas: o texto termina no meio da p. 11, as referências no topo da p. 12, e os apêndices ocupam as p. 13–25. A Seção 8 ficou com 8.1 Protocolo, 8.2 Métricas e HiGHS, 8.3 Versões, 8.4 Comparação (inclui grafos×matricial, SA, Std e Mann-Whitney, em uma frase cada) e 8.5 Efeito do PR (com a ressalva). Saíram as subseções de significância, esforço computacional e limitações (as limitações viraram uma frase nas Conclusões). A versão longa está guardada em `/private/tmp/claude-501/s/359761426188/scratchpad/artigo_final_mh_15p.tex`, e o pedaço com as Seções 8–9 longas, em `.../scratchpad/secoes_8_9.tex` (pasta temporária). **Ressalva importante:** o lote PR usou um código reimplementado. O GA + PR avaliou 4,5–7,2× menos soluções que o GA, e o GRASP + PR com grafos 1,4–1,7× mais que o GRASP com grafos, então o efeito do PR está confundido com o da implementação. Isso está dito no texto, na Seção 8.5. Arquivos novos:

- `algorithms/final_construtiva.tex`, `final_grasp_grafos.tex`, `final_ga.tex` e `path_relinking.tex`: os quatro pseudocódigos do PDF da Luciana, a pedido. As palavras-chave estão em português, e o conjunto de candidatas se chama $J_i$, como no texto. Há duas correções para seguir o código: as facilidades disponíveis alternam entre os reinícios, em vez de serem sorteadas, e a lista elite do GA é atualizada a cada geração, fora do bloco da reconexão. A gulosa com reinícios e o GRASP matricial ficaram sem pseudocódigo, como no PDF dela. O resumido e o completo continuam usando os originais. Com isso, o PDF caiu para 22 páginas.
- `tables/final_parametros.tex`, escrita à mão.
- `tables/final_resultados.tex`, `final_efeito_pr.tex`, `final_highs.tex`, `final_avaliacoes.tex` e `final_testes.tex`, geradas por `scripts/gerar_tabelas_final.py`, que também imprime todos os números citados no texto.
- `tables/final_instancias.tex` e `final_versoes.tex`, estáticas, adaptadas de `artigo_mh.tex`.
- `diagrams/fluxo_grasp.pdf` e `fluxo_ga.pdf`, cópias de `outputs/fluxos_slides/`.

Conferência com o .tex do Overleaf (`~/Downloads/Metaheuristica_artigoFINAL.zip`, que traz `main.tex`, `references.bib` e a figura dos resultados):
- O modelo (1)–(9) e as fórmulas de $J_i$, $q_{ij}$, $\rho_{ij}$, RCL, ligações, $Z(s')<Z(s)$, $(\pi,\phi)$, as duas distâncias do PR e o Gap coincidem com as nossas. Só muda a notação, que segue a do resumido: $F \to J$, $C \to I$, $u_j \to C_j$, $E \to P$, $L \to A$, $\mathcal{C}_i \to J_i$.
- Os pseudocódigos são os mesmos que transcrevi do PDF.
- As referências são as mesmas seis. Na Maia et al., a lista completa de autores e o número 8 foram copiados para o `refs.bib`, o que também afeta o resumido e o completo. Na Feo e Resende, mantive as páginas 109–133; o .bib dela tem 109–134.
- A figura dos resultados não entrou, porque no corpo ficam só os fluxogramas.

A pedido, saíram do Apêndice C as tabelas de instâncias, testes de Mann-Whitney, HiGHS, avaliações por rodada, resumo das versões e custos das Versões 0–2, junto com as remissões a elas no texto. O apêndice ficou com os parâmetros, os resultados (duas tabelas), o efeito do PR e a Versão 3, e o PDF tem 20 páginas. Os arquivos dessas tabelas continuam em `tables/`, e o `gerar_tabelas_final.py` ainda os gera.

Aproximação ao artigo da Luciana, a pedido, com o .tex dela. O corpo foi de ~10,5 para ~13 páginas, e o PDF tem 23. Resumo, Introdução e Revisão ficaram como estavam, porque ela achou esses trechos longos no original. Mudanças:
- Seção 4: parágrafo de abertura e duas subseções dela, "Decodificação construtiva utilizada pelo Algoritmo Genético" e "Tratamento da viabilidade".
- Seções 5–7: títulos de subseção dela. A Seção 6 foi dividida como a dela (Representação, População inicial, Decodificação, Seleção, Elitismo), e a Seção 7 ganhou o parágrafo final dela.
- 8.4: a tabela-resumo `tables/final_resumo.tex` (Tabela 2) no corpo, com o custo médio dos 8 métodos e o posto médio, mais os parágrafos dela sobre tempos e desvio-padrão, com os nossos números.
- 8.5: a figura `figures/final_distancia_pr.pdf`, com o mesmo desenho da dela (azul GRASP, vermelho GA, tracejado sem PR), mas outra referência. A dela mede a melhoria sobre a própria BIni, que não compara métodos. Testei a gulosa como referência, mas as curvas oscilavam com a qualidade dela. Ficou a distância ao menor custo médio da instância.
- Seção 9: a estrutura de parágrafos da conclusão dela, com os fatos corrigidos (o GA é melhor nas instâncias pequenas, e não nas grandes).

Depois, a pedido, saíram também as tabelas do efeito do PR e da Versão 3, que repetiam números da Tabela 2 e das Tabelas 4–5. O Apêndice C ficou com os parâmetros e as métricas completas, e o PDF tem 22 páginas.

Depois, a pedido ("o mais parecido com o dela; o que não acrescentamos pode ter o mesmo texto"), o corpo foi reescrito a partir do `main.tex` da Luciana: resumo, introdução, revisão, formulação e Seções 4–9 usam o texto dela, na nossa notação. O texto próprio ficou só onde temos conteúdo que ela não tem: a gulosa, as variantes matriciais e com SA (nova 5.5), as versões (8.3, em três parágrafos), o HiGHS (três frases em 8.2), a comparação dos 8 métodos e a ressalva do PR. Também adotamos os títulos de seção dela e os nomes de métrica AvgV e StdV, inclusive nas tabelas. Saíram acréscimos meus: o tamanho do modelo, o exemplo numérico da RCL, as justificativas da ordem dos clientes e do bônus, e as perguntas de pesquisa. O texto dela foi corrigido onde contradizia o código ou os dados:
- 700 rodadas em 8 processos;
- as facilidades disponíveis "em parte das construções";
- a preferida usada com "vantagem suficiente";
- os imigrantes "aleatórios";
- o GA "competitivo nas grandes".

O PDF tem 24 páginas, e o texto vai até a p. 15. A versão anterior está em `/private/tmp/claude-501/s/359761426188/scratchpad/artigo_final_mh_antes_luciana.tex`.

Por fim, a pedido, a Figura 1 ficou igual à dela. Ela mostra a redução média do AvgV em relação ao BIni de cada método, $(\text{BIni} - \text{AvgV})/\text{BIni}$, com barras de StdV/BIni. Os valores conferem com o PNG dela. O visual também é o dela: título, legenda em cima, subtítulo e "Gulosa = 0%". A figura é gerada em `figures/final_melhoria_bini.pdf` por `figura_melhoria()` e substitui a de distância ao menor AvgV. O texto da 8.5 avisa que essa métrica mede quanto a busca melhora a construção e não compara a qualidade entre métodos: o GA sem PR tem a maior redução em todas as instâncias, mas não o menor AvgV.

A versão de 11 páginas está em `/private/tmp/claude-501/s/359761426188/scratchpad/artigo_final_mh_11p.tex`.

Depois, a pedido, saíram os fluxogramas, que já tinham sido entregues à professora: o Apêndice A em paisagem, o `pdflscape` e as remissões no texto. Os arquivos `diagrams/fluxo_*.pdf` continuam no repositório. Entraram no corpo três diagramas do resumido, todos sobre o mesmo exemplo (3 facilidades, 4 clientes, conflito entre C1 e C3, ótimo 241). As contas dos três foram conferidas com os dados e com os parâmetros do texto final.
- **Figura 1** (`exemplo_cflp`, 0,75\textwidth), na Seção 3: a instância e a solução ótima.
- **Figura 2** (`grasp_grafos`), na Seção 5: 270 → ampliação 264 → inclusão de C1 em F1 → 241.
- **Figura 3** (`ga_cromossomo`, 0,95\textwidth), na Seção 6.3: a favorita vence por 15 − 4 < 12, com custo 241 contra 243 sem ela.

A figura dos resultados passou a ser a Figura 4. As figuras usam `[!t]` e ficam no início da sua seção. O `flafter` impede que uma figura apareça acima do título da sua seção, e o `placeins` não deixa figura pendente na troca de seção, o que antes gerava páginas quase vazias.

Para caber, saíram trechos que repetiam outras seções:
- a 4.3, reduzida a um parágrafo que remete à 6.3;
- o 2º parágrafo da Revisão, que repetia a Formulação;
- o parágrafo da lista elite no fim da 5.4;
- a parada do GA no fim da 6.5;
- o parágrafo final da Seção 7;
- a lista de métricas da Introdução;
- o parágrafo de protocolo das Conclusões e o parágrafo das Conclusões que repetia o efeito do PR (a frase do SA foi para o 3º parágrafo);
- o parágrafo dos tempos da 8.4, encurtado;
- na Introdução, a descrição da rede de transporte, encurtada;
- nas aberturas das Seções 4, 5, 6 e 7 e na 5.2, frases repetidas;
- na 6.1, as duas ordenações, que já estão na 6.2;
- no fim da 7.1 e da 7.2, as frases de resumo.

Os dois parágrafos de trabalhos futuros viraram um só. O PDF tem 21 páginas: os Agradecimentos terminam na p. 15, as referências ocupam a p. 16, e os apêndices (A Pseudocódigos, B Tabelas) começam na p. 16. A versão com os fluxogramas está em `/private/tmp/claude-501/s/359761426188/scratchpad/artigo_final_mh_com_fluxogramas.tex`.

Depois, a pedido, os títulos ganharam espaço. O modelo SBPO põe 3 pt antes e 0 pt depois, e esses espaços só esticam com `\flushbottom`; com o nosso `\raggedbottom`, os títulos ficavam colados no texto. No preâmbulo, `\titlespacing*` (o modelo carrega o `titlesec`) dá às seções 8 pt antes e 4 pt depois, e às subseções 6 pt e 2 pt. O `sbpo-template.sty` não foi alterado. Com isso, os Agradecimentos passaram para o meio da p. 16, e o PDF tem 22 páginas. Depois, o modelo (1)–(9) passou a poder quebrar entre páginas (`\allowdisplaybreaks` só nele, com `\\*` para manter juntos os domínios (7)–(9)). Agora (1)–(6) ocupam o pé da p. 3, que antes ficava vazio, e (7)–(9) vão para a p. 4. Os Agradecimentos subiram umas 10 linhas, mas continuam na p. 16. Com o modelo dividido, a Figura 1, que ficava no topo da p. 4, separava (7)–(9) do resto do modelo. Ela passou para depois do parágrafo que a explica, com `[!htb]`, e (7)–(9) agora emendam no topo da p. 4.

Depois, a pedido, saiu a Figura 1 (`exemplo_cflp`), e a figura da decodificação do AG (`ga_cromossomo`) foi trocada por `diagrams/ga_cromossomo_operadores.png`. A figura nova junta o painel (a) da Figura 6 do resumido (o cromossomo) com os painéis (b) cruzamento e (c) mutação da Figura 7, na mesma escala, e as letras já ficam em sequência. Ela é gerada por `relatorio/scripts/compor_figura_ga.py`, que recorta os painéis dos dois PNGs. No texto: saiu o parágrafo da Figura 1 na Seção 3; a Figura 1 (GRASP com grafos) descreve o exemplo numa frase (3 facilidades, 4 clientes, conflito C1–C3, ótimo 241); a 6.1 comenta o painel (a), explicando que "favorita" é a facilidade preferencial; a 6.3 perdeu o exemplo da decodificação (15 − 4 < 12; 243 → 241); e a 6.4 ganhou um parágrafo sobre (b) e (c). As figuras agora são: 1 GRASP com grafos (p. 7), 2 AG (p. 9) e 3 resultados (p. 14). O PDF tem 21 páginas, e os Agradecimentos voltaram à p. 15. A versão anterior está em `/private/tmp/claude-501/s/359761426188/scratchpad/artigo_final_mh_com_fig1.tex`.

Depois, a pedido, a 4.3 voltou a ter os parágrafos 1, 3 e 4 da Luciana (cromossomo e decodificação pela mesma rotina; listas de preferenciais e bônus; os dois componentes e a viabilidade). O 2, da população inicial, ficou só na 6.2. Para os Agradecimentos não se partirem entre as pp. 15 e 16, saíram duas frases repetidas: a da 8.5 que descrevia cores e traços da figura, já descritos na legenda, e a das Conclusões sobre ligações e rede de transporte separarem estrutura e quantidades, já dita na 5.1. Também foi enxugada uma frase do parágrafo das dificuldades. O corpo termina no fim da p. 15, as referências começam na p. 16, e o PDF tem 21 páginas.

A 5.3 passou a citar a parte inferior da Figura 1 (os três movimentos sobre as ligações). O corpo continua terminando na p. 15.

Depois, a pedido, a 5.3 foi corrigida para seguir o código (`fechar_ou_trocar` em `codigos/grasp.py`, igual na v3 e no lote PR do servidor). Quando é possível, o fechamento é tentado com probabilidade 1/2, ou sempre, se a facilidade não transporta carga; a substituição ocorre nos demais casos ou quando o fechamento falha. Antes, o texto dizia que a substituição só ocorria quando o fechamento era impossível. A 5.5 ganhou um parágrafo que compara as variantes matriciais com o GRASP com grafos: elas usam a mesma construção e o mesmo fechamento ou substituição, mas a busca começa sem a ampliação das ligações, os conflitos são tratados por rejeição e cada vizinho é avaliado sem resolver um fluxo. Na 8.4, a explicação do mecanismo passou a remeter à 5.5. A pedido, o corpo pode passar de 15 páginas: agora os Agradecimentos estão no topo da p. 16, e o PDF tem 21 páginas.

Depois, a pedido, o texto foi revisado para não parecer gerado por IA. Saíram os dois pontos da prosa, que viraram vírgula, ponto ou conjunção (ficaram só os de notação de conjunto, como $\{j \in J : r_j > 0\}$, e os dois pontos automáticos das legendas, "Figura 1:"). Não havia travessões no texto. Também foram trocadas conexões repetidas e frases de efeito: "Dessa forma" (4 para 1), "Consequentemente", "Nesse contexto", "De modo geral", "Em particular", "Uma curiosidade observada foi", "pouquíssimas", "sobretudo" e "Esse critério busca". Nenhum número nem afirmação mudou. A versão anterior está em `/private/tmp/claude-501/s/359761426188/scratchpad/artigo_final_mh_antes_revisao.tex`.

Depois, a pedido ("se a Luciana não comentou, não coloque"), saiu o HiGHS do artigo: o parágrafo da 8.2, a frase da Introdução, as comparações com o limite inferior e com o ótimo na 8.4 e as duas referências, que deixam de ser citadas. Onde o texto dizia "ótimo" na toy, passou a dizer "menor custo" ou "mesmo AvgV", e as Conclusões usam "menores custos médios". A frase de trabalhos futuros agora segue a dela (comparar com limitantes inferiores obtidos por métodos exatos). Os números do HiGHS continuam em `gerar_tabelas_final.py` e na versão anterior, em `/private/tmp/claude-501/s/359761426188/scratchpad/artigo_final_mh_com_highs.tex`.

Revisão geral, a pedido. Referências cruzadas: todas as figuras, tabelas e algoritmos são citados, todas as `\ref` têm rótulo, as sete referências do .bib usadas estão citadas e cada "Seção X" aponta para a seção certa. Três correções: (1) a 8.4 dizia que o GA + PR "obteve o menor Gap" na I_1000, mas o menor é o do GRASP + SA (0,18%) e o maior, o do GA (7,59%); o texto agora diz que o GA tem o maior Gap, embora com custo maior; (2) a Introdução dizia que as incompatibilidades eram "representadas por ligações no grafo de conflitos", e agora diz que o grafo de conflitos as representa e as ligações representam a solução; (3) a Tabela 3 usava "fechamento ou troca", e passou a "fechamento ou substituição", como no texto. Conferidos com os dados: as três últimas posições (GRASP, GRASP + SA e gulosa) em todas as instâncias, as razões de avaliações (4,5 a 7,2 e 1,4 a 1,7) e o StdV máximo de 1,2%.

A 8.3 ganhou um parágrafo sobre o GA antigo (Versões 0 a 2: lista de preferência com ruído, primeira facilidade disponível, população 60, parâmetros fixos) e sua troca na Versão 3. A história das versões do GRASP e do GA fica toda na 8.3, e não no fim das Seções 5 e 6 como no resumido.

Pendências: o número de processos do lote PR (não citado no texto); os parâmetros do GRASP matricial no código da V3.

## Passos de execução

1. Criar `relatorio/artigo_final_mh.tex` a partir do preâmbulo do resumido (o resumido e o completo ficam intactos).
2. Transcrever as Seções 1–7 e 9 do final já cortadas e na notação unificada, e inserir os trechos de variações do resumido.
3. Escrever a 8.4 (versões) e a 8.5 (8 métodos).
4. Estender `gerar_resultados.py` → tabela dos 8 métodos, tabela do efeito do PR e colunas de PR em `parametros.tex`.
5. Pseudocódigos: blocos de PR + `path_relinking.tex`.
6. Anexo A com os fluxogramas em paisagem.
7. Compilar e medir: corpo ≤ 15 páginas; se passar, cortar primeiro na Revisão e na 8.5.

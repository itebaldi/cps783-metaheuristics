# Plano: um arquivo de código por seção do artigo (`metaheuristics/trabalho/codigos/`)

## Como usar este arquivo

O plano original usa a numeração do artigo resumido. A atualização de 2026-12-13 registra
a correspondência dos módulos de PR com a Seção 7 do artigo final.

1. Leia as seções 1 a 6 inteiras antes de mexer no código. As decisões da seção 2 **já foram tomadas
   com a usuária**: não as rediscuta.
2. Faça as etapas da seção 7 **em ordem**. Cada etapa tem um critério de pronto e os comandos que o
   conferem. A ordem evita importações circulares (veja a seção 9).
3. Ao terminar cada item, troque `[ ]` por `[x]` **neste arquivo** e acrescente uma linha ao
   **Registro de progresso** (seção 10), com a data, a etapa e o resultado dos comandos.
4. Se uma etapa falhar, anote a falha no registro, com a saída do comando, antes de tentar outra
   coisa. Nunca "conserte" uma diferença de rastro mudando o script de conferência.
5. **Não faça commit nem push** sem pedido explícito da usuária. Quando ela pedir, o commit vai
   direto na `main`, sem branch e sem linhas de atribuição. O `metaheuristics/trabalho/.DS_Store`
   aparece modificado no git: ignore-o e não o commite.
6. A usuária escreve em português. Responda em português.

---

## 1. Contexto e objetivo

O pacote `metaheuristics/trabalho/codigos/` reimplementa, de forma didática, os métodos do artigo
resumido `metaheuristics/trabalho/relatorio/artigo_resumido_mh.tex` (MS-CFLP-CI: localização de
facilidades capacitadas com clientes incompatíveis). Hoje ele tem um arquivo por método e um
`utils.py` de cerca de 2.000 linhas com tudo o que é comum.

A usuária quer **ler o código e o artigo ao mesmo tempo**. Para isso, cada arquivo deve corresponder
a uma seção do artigo, com as funções na ordem em que o artigo as apresenta.

**A refatoração não muda o comportamento.** Toda etapa termina com a conferência de rastro da seção 6.
Ela compara, avaliação por avaliação, cada método antes e depois da mudança.

### Estado de partida (commit `0fe2a76`, na `main`)

| Arquivo | Linhas | Conteúdo |
|---|---|---|
| `utils.py` | 1972 | instância, custo, construção, vizinhança matricial, grafos, Metropolis, motor do PR e controle da rodada |
| `gulosa.py` | 214 | gulosa com reinícios |
| `grasp.py` / `grasp_sa.py` | 92 / 108 | GRASP e GRASP + SA (laços quase iguais) |
| `grasp_grafos.py` / `grasp_sa_grafos.py` | 92 / 127 | GRASP com grafos, com e sem SA (laços quase iguais) |
| `grasp_pr_grafos.py` | 212 | GRASP com grafos + Path Relinking |
| `ga.py` | 643 | algoritmo genético |
| `ga_pr.py` | 211 | GA + Path Relinking |

Hoje `pytest tests/trabalho/codigos` aprova **21 testes**, e o `ruff check` e o `ruff format --check`
passam nos 21 arquivos.

### Seções do artigo que têm código (números conferidos no `.aux` em 2026-12-12)

| Seção | Rótulo | Título | Algoritmo | Figuras |
|---|---|---|---|---|
| 3 | `sec:definicao_problema` | Definição do Problema | | |
| 5 | `sec:construtiva` | Heurística Construtiva | 1 `alg:construcao`, 2 `alg:gulosa` | 1 `fig:construcao-gulosa-grasp` |
| 6.1 | `subsec:grasp_sa` | GRASP e GRASP com Simulated Annealing | 3 `alg:grasp-sa` | 2 `fig:grasp-sa` |
| 6.2 | `subsec:grasp_sa_grafos` | GRASP com Grafos, com e sem Simulated Annealing | 4 `alg:grasp-sa-grafos` | 4 `fig:grasp-grafos` |
| 7 | `sec:populacional` | Metaheurística Populacional | 5 `alg:ga` | 6 `fig:ga-cromossomo`, 7 `fig:ga-operadores` |
| 8.1 | `subsec:protocolo` | Instâncias e Protocolo | | |

Os números podem mudar se o artigo for editado. Nas docstrings, cite **o número e o rótulo**, por
exemplo `Section 6.1 (subsec:grasp_sa)`, para que a referência continue rastreável.

---

## 2. Decisões já tomadas (não rediscutir)

| # | Decisão |
|---|---|
| D1 | Um arquivo por seção ou subseção de método: `construtiva.py` (Seção 5), `grasp.py` (6.1), `grasp_grafos.py` (6.2) e `ga.py` (7). |
| D2 | O `grasp_sa.py` é absorvido pelo `grasp.py`, e o `grasp_sa_grafos.py`, pelo `grasp_grafos.py`. Cada arquivo continua com uma função pública por método. Os dois laços viram um só, com o parâmetro `usar_sa`, como nos Algoritmos 3 e 4, que já tratam os dois métodos juntos. |
| D3 | O `gulosa.py` vira `construtiva.py`, porque a Seção 5 apresenta a construção usada por todos os métodos (Algoritmo 1) e a gulosa (Algoritmo 2). A função pública continua `executar_gulosa`. |
| D4 | **`utils.py` enxuto**: fica só o que não é método. São a definição do problema (Seção 3: instância, leitura, custo e viabilidade) e o controle da rodada (Seção 8.1: sementes e limite de tempo). Todo o resto vai para o arquivo da seção que o descreve. |
| D5 | **Path Relinking como está**: `grasp_pr_grafos.py` e `ga_pr.py` continuam arquivos separados, porque o artigo ainda não descreve o PR (a Seção 9 o cita como trabalho futuro). Só o motor do PR (`SolucaoElite`, `reconectar`, `atualizar_elite` e `sortear_guia`) sai do `utils.py`, para um arquivo novo, `path_relinking.py`. |
| D6 | Comportamento idêntico: a mesma sequência de avaliações para cada semente, conferida pelo script da seção 6. |
| D7 | Duas renomeações para igualar os nomes do pseudocódigo: `propor_fechamento_ou_troca` passa a `fechar_ou_trocar` (\FecharOuTrocar, Algoritmos 3 e 4), e `resolver_rede_transporte` passa a `fluxo_minimo` (\FluxoMinimo, Algoritmo 4). Fora isso, os nomes só mudam pelo prefixo `_` (D8) e pelas letras soltas (D9). |
| D8 | Regra do prefixo `_`: o nome usado só dentro do próprio arquivo é interno e leva `_`. O nome importado por outro módulo ou por um teste é público. A lista exata está na seção 4. |
| D9 | Regras da usuária, que continuam valendo: nomes didáticos, sem letras soltas (inclusive `E`, `M`, `a`, `b`, `x` e `y`, que entraram com o PR), docstrings em inglês no padrão numpy, tipos em todas as entradas e saídas e um teste por metaheurística. Os testes de unidade do PR, já aprovados, ficam e só mudam de arquivo e de importação. Não crie testes novos. |

### Fora do escopo

- O artigo (`.tex`), os notebooks (`*.ipynb`), os scripts de `metaheuristics/trabalho/servidor/` e a
  biblioteca `metaheuristics/utils/`. Nenhum deles importa `codigos` (conferido com `grep` em
  2026-12-12).
- Mudar parâmetros, algoritmos ou a ordem das chamadas ao gerador aleatório.
- Otimizar desempenho.

---

## 3. Estrutura final

```
metaheuristics/trabalho/codigos/
├── __init__.py          # índice: seção do artigo → arquivo → funções públicas
├── utils.py             # Seção 3 (problema) e Seção 8.1 (protocolo da rodada)
├── construtiva.py       # Seção 5: Algoritmo 1 (construção) e Algoritmo 2 (gulosa)
├── grasp.py             # Seção 6.1: Algoritmo 3 (GRASP e GRASP + SA)
├── grasp_grafos.py      # Seção 6.2: Algoritmo 4 (GRASP com grafos, com e sem SA)
├── ga.py                # Seção 7: Algoritmo 5 (GA)
├── path_relinking.py    # motor do PR (fora do artigo, Seção 9: trabalho futuro)
├── grasp_pr_grafos.py   # GRASP com grafos + PR (fora do artigo)
└── ga_pr.py             # GA + PR (fora do artigo)

tests/trabalho/codigos/
├── __init__.py, conftest.py          # sem mudança
├── test_construtiva.py               # era test_gulosa.py (1 teste)
├── test_grasp.py                     # + o teste de test_grasp_sa.py (2 testes)
├── test_grasp_grafos.py              # + o teste de test_grasp_sa_grafos.py (2 testes)
├── test_ga.py                        # só importações (2 testes)
├── test_path_relinking.py            # era test_utils.py (7 testes)
├── test_grasp_pr_grafos.py           # só importações e nomes (3 testes)
└── test_ga_pr.py                     # só importações e nomes (4 testes)
```

O total continua em **21 testes**, com os mesmos nomes de função de teste.

Importações finais entre os módulos, sem ciclos:
- `utils` não importa nada de `codigos`.
- `path_relinking` não importa nada de `codigos`, porque é genérico.
- `construtiva` importa só de `utils`.
- `grasp` importa de `utils` e `construtiva`.
- `grasp_grafos` importa de `utils`, `construtiva` e `grasp`.
- `ga` importa de `utils`, `construtiva` e `grasp`.
- `grasp_pr_grafos` importa de `utils`, `construtiva`, `grasp_grafos` e `path_relinking`.
- `ga_pr` importa de `utils`, `ga` e `path_relinking`.

---

## 4. Para onde vai cada nome

A coluna **Visibilidade** já aplica a regra D8. "Novo nome" vazio significa que o nome não muda.

### `utils.py` (fica: Seções 3 e 8.1)

| Nome | Novo nome | Visibilidade |
|---|---|---|
| `VetorInteiro`, `Alocacao` | | público |
| `Instancia`, `ler_instancia` | | público |
| `_validar_instancia`, `_extrair_inteiro`, `_extrair_vetor`, `_extrair_matriz` | | interno |
| `facilidades_usadas`, `custo_solucao`, `erros_da_solucao` | | público |
| `FimDaRodada`, `ResultadoRodada`, `RegistroRodada`, `Busca`, `executar_rodada` | | público |

**Não mude** `RegistroRodada` nem `executar_rodada` de arquivo, de nome ou de assinatura. O script
da seção 6 substitui `utils.RegistroRodada` e depende disso.

### `path_relinking.py` (novo; sai de `utils.py`)

| Nome atual | Novo nome | Visibilidade |
|---|---|---|
| `E` (TypeVar) | `Estado` | público |
| `M` (TypeVar) | `Movimento` | público |
| `DISTANCIA_MINIMA_GUIA` | | público |
| `SolucaoElite`, `reconectar`, `atualizar_elite`, `sortear_guia` | | público |

Use `TypeVar("Estado")` e `TypeVar("Movimento")`, e atualize as anotações (`SolucaoElite[Estado]`,
`Callable[[Estado, Estado], list[Movimento]]` etc.) e as docstrings que citam `E` e `M`.

### `construtiva.py` (era `gulosa.py`; recebe parte do `utils.py`)

| Nome | Origem | Visibilidade |
|---|---|---|
| `EscolhaFacilidade` | utils | público |
| `construir_alocacao` | utils | público |
| `facilidades_abertas_por_razao` | utils | público |
| `RUIDO_MAXIMO`, `FRACAO_ABERTURA_MINIMA` | gulosa | público (constantes) |
| `_escolher_menor_transporte`, `_escolher_com_ruido`, `_ordem_aleatoria`, `_buscar` | gulosa | interno |
| `executar_gulosa` | gulosa | público |

### `grasp.py` (absorve `grasp_sa.py` e a parte matricial do `utils.py`)

| Nome atual | Origem | Novo nome | Visibilidade |
|---|---|---|---|
| `ALPHA_CONSTRUCAO` | utils | | público |
| — | (novo, ver 7.4) | `notas_grasp` | público (o GA usa) |
| `escolher_da_lista_restrita` | utils | `_escolher_da_lista_restrita` | interno |
| `construir_solucao_grasp` | utils | | público (grafos usa) |
| `PASSOS_BUSCA_LOCAL` (grasp) e `PASSOS_RECOZIMENTO` (grasp_sa) | ambos = 120 | `PASSOS_BUSCA_LOCAL` | público |
| `MAXIMO_TENTATIVAS_TRANSFERENCIA` | utils | | público (constante) |
| `_propor_transferencia_ou_troca` | utils | | interno |
| `PROBABILIDADE_FECHAMENTO`, `AMOSTRA_ORIGENS`, `AMOSTRA_DESTINOS` | utils | | público (grafos usa a primeira) |
| `Reparo` | utils | | público (grafos usa) |
| `propor_fechamento_ou_troca` | utils | `fechar_ou_trocar` | público (grafos usa) |
| `_escolher_reposicao`, `_reparar_fechamento` | utils | | interno |
| `vizinho_matricial` | utils | `_vizinho_matricial` | interno |
| `FATOR_TEMPERATURA_INICIAL`, `FATOR_RESFRIAMENTO`, `TEMPERATURA_MINIMA` | grasp_sa | | público (grafos usa as duas últimas) |
| `aceita_metropolis` | utils | | público (grafos usa) |
| `_buscar` | grasp + grasp_sa | `_buscar(..., *, usar_sa: bool)` | interno |
| `executar_grasp`, `executar_grasp_sa` | grasp, grasp_sa | | público |

### `grasp_grafos.py` (absorve `grasp_sa_grafos.py` e a parte de grafos do `utils.py`)

| Nome atual | Origem | Novo nome | Visibilidade |
|---|---|---|---|
| `Ligacoes` | utils | | público |
| `criar_grafo_conflitos` | utils | | público (PR usa) |
| `resolver_rede_transporte` | utils | `fluxo_minimo` | público (PR usa) |
| `ALPHA_ARCOS` | utils | `ALPHA_ARCOS = ALPHA_CONSTRUCAO` | público (constante) |
| `_ArcosCandidatos` | utils | | interno |
| `construir_ligacoes_grasp` | utils | `_construir_ligacoes` | interno |
| `SolucaoLigacoes`, `construir_solucao_ligacoes` | utils | | público (PR usa) |
| `PASSOS_BUSCA_LOCAL` (grafos) e `PASSOS_RECOZIMENTO` (sa_grafos) | ambos = 80 | `PASSOS_BUSCA_LOCAL` | público (PR usa) |
| `_propor_ligacoes`, `_reparar_ligacoes` | utils | | interno |
| `vizinho_ligacoes` | utils | `_vizinho_ligacoes` | interno |
| `TEMPERATURA_INICIAL` (100) | grasp_sa_grafos | | público (constante) |
| `busca_local_ligacoes` | utils | ganha `temperatura_inicial: float \| None = None` | público (PR usa) |
| `_buscar` | grafos + sa_grafos | `_buscar(..., *, usar_sa: bool)` | interno |
| `executar_grasp_grafos`, `executar_grasp_sa_grafos` | ambos | | público |

`FATOR_RESFRIAMENTO`, `TEMPERATURA_MINIMA` e `aceita_metropolis` são **importados de `grasp.py`**,
porque o artigo diz que o GRASP + SA com grafos usa "o critério e o β do GRASP + SA". Não os
redefina.

### `ga.py`

Os nomes não mudam. A única mudança de código é o `_escolher_com_favorita` passar a usar
`grasp.notas_grasp` (7.5). O resto é reordenação. Continuam públicos `Cromossomo`, `Individuo`,
`SEM_FAVORITA`, `TAMANHO_POPULACAO`, `Intensificacao`, `avaliar_cromossomo`, `evoluir` e
`executar_ga`, porque o PR e os testes os usam.

### `grasp_pr_grafos.py` e `ga_pr.py`

Só mudam as importações, o nome `fluxo_minimo` e os nomes de uma letra (7.6).

---

## 5. Convenções de cada arquivo

### Ordem dentro do arquivo

1. A docstring do módulo (modelo abaixo).
2. As importações, uma por linha (o ruff está com `force-single-line`).
3. As constantes, na ordem em que o artigo as cita. A docstring de cada uma diz o símbolo e o valor
   do artigo, por exemplo `"""Width α of the restricted candidate list (Section 6.1)."""`.
4. Os tipos e dataclasses, na ordem do artigo. Exceção: `FASES` fica logo depois da classe `Fase`.
5. Os blocos de funções **na ordem em que o artigo os apresenta**. Cada bloco abre com um cabeçalho
   no estilo do `utils.py` atual:
   ```python
   # ---------------------------------------------------------------------------
   # Restricted candidate list (Section 6.1, Figure 2a)
   # ---------------------------------------------------------------------------
   ```
6. O laço principal (`_buscar` ou `evoluir`), que corresponde ao algoritmo da seção.
7. As funções públicas `executar_*`, no fim do arquivo.

Sem `from __future__ import annotations`: uma classe usada numa anotação tem de ser definida antes.
Por isso as dataclasses ficam no topo (item 4).

### Docstring do módulo (modelo, em inglês)

```python
"""GRASP and GRASP with simulated annealing on the allocation matrix.

Article: Section 6.1 (subsec:grasp_sa), "GRASP e GRASP com Simulated
Annealing", Algorithm 3 (alg:grasp-sa) and Figure 2 (fig:grasp-sa).

<one paragraph summarising the method, as today>

Correspondence with the article
-------------------------------
- α of the restricted candidate list: ``ALPHA_CONSTRUCAO``.
- "Regra de escolha" of Algorithm 3: ``notas_grasp`` and
  ``_escolher_da_lista_restrita``.
- ...
"""
```

Use exatamente as listas de correspondência da seção 8. Os termos do artigo ficam em português,
entre aspas, e o resto da docstring em inglês.

### Docstrings das funções

As funções movidas mantêm as docstrings atuais. Atualize só:
- os nomes que mudaram (`fechar_ou_trocar`, `fluxo_minimo` e os prefixos `_`);
- referências a outros módulos (por exemplo, "the restricted candidate list of the GRASP" →
  "the restricted candidate list of ``grasp.construir_solucao_grasp``").

Não acrescente seções "Notes" ou "See Also".

---

## 6. Conferência de comportamento (rastro determinístico)

O script abaixo roda cada um dos 8 métodos em 2 instâncias (*toy* e I_50) com 2 sementes, num total
de 32 rodadas.
- **Parada:** em vez do limite de tempo, cada rodada para após 800 avaliações.
- **Prazo:** a gulosa fica sempre na abertura mínima, porque o prazo é infinito.
- **Fases do GA:** a fração de tempo do GA é contada em avaliações.
- **Rastro:** é a sequência (custo, inicial, resumo da alocação, resumo das abertas) de todas as
  soluções registradas.

Duas execuções do mesmo código dão rastros idênticos, mesmo com `PYTHONHASHSEED` diferente
(conferido em 2026-12-12). A execução leva cerca de 30 s.

Salve o script **no seu scratchpad**, fora do repositório, como `rastro_metodos.py`. Ele procura cada
método primeiro no local novo e depois no antigo, e por isso serve antes, durante e depois da
refatoração.

```python
"""Grava ou confere o rastro determinístico de cada método de codigos/.

Uso, a partir da raiz do repositório:
    PYTHONHASHSEED=0 venv/bin/python rastro_metodos.py gravar  <arquivo.json>
    PYTHONHASHSEED=0 venv/bin/python rastro_metodos.py conferir <arquivo.json>
"""

import hashlib
import importlib
import json
import math
import sys
from pathlib import Path

from metaheuristics.trabalho.codigos import utils

PACOTE = "metaheuristics.trabalho.codigos"
LIMITE_AVALIACOES = 800
SEMENTES = (42, 101)
INSTANCIAS = {
    "toy": "tests/trabalho/toy.txt",
    "I_50": "metaheuristics/trabalho/inputs/I_50.txt",
}
# Cada método aponta para o local novo e, depois, para o antigo.
METODOS = {
    "gulosa": ["construtiva:executar_gulosa", "gulosa:executar_gulosa"],
    "grasp": ["grasp:executar_grasp"],
    "grasp_sa": ["grasp:executar_grasp_sa", "grasp_sa:executar_grasp_sa"],
    "grasp_grafos": ["grasp_grafos:executar_grasp_grafos"],
    "grasp_sa_grafos": [
        "grasp_grafos:executar_grasp_sa_grafos",
        "grasp_sa_grafos:executar_grasp_sa_grafos",
    ],
    "grasp_pr_grafos": ["grasp_pr_grafos:executar_grasp_pr_grafos"],
    "ga": ["ga:executar_ga"],
    "ga_pr": ["ga_pr:executar_ga_pr"],
}


class RegistroContado(utils.RegistroRodada):
    """Registro que para por número de avaliações e guarda o rastro."""

    criados: list["RegistroContado"] = []

    def __init__(self, limite_segundos: float) -> None:
        super().__init__(limite_segundos)
        self.prazo = math.inf
        self.rastro: list[list] = []
        self.verificacoes = 0
        RegistroContado.criados.append(self)

    def fracao_consumida(self) -> float:
        return self.avaliacoes / LIMITE_AVALIACOES

    def verificar_prazo(self) -> None:
        self.verificacoes += 1
        if self.avaliacoes >= LIMITE_AVALIACOES or self.verificacoes > 10**7:
            raise utils.FimDaRodada

    def registrar(self, custo, alocacao, abertas, *, inicial=False):
        self.verificar_prazo()
        self.rastro.append(
            [
                int(custo),
                bool(inicial),
                hashlib.sha1(alocacao.tobytes()).hexdigest()[:12],
                hashlib.sha1(abertas.tobytes()).hexdigest()[:12],
            ]
        )
        return super().registrar(custo, alocacao, abertas, inicial=inicial)


def localizar(caminhos: list[str]):
    for caminho in caminhos:
        modulo, funcao = caminho.split(":")
        try:
            return getattr(importlib.import_module(f"{PACOTE}.{modulo}"), funcao)
        except (ModuleNotFoundError, AttributeError):
            continue
    raise ImportError(f"Nenhum destes existe: {caminhos}")


def medir() -> dict[str, dict]:
    utils.RegistroRodada = RegistroContado
    resultado = {}
    for nome_instancia, caminho in INSTANCIAS.items():
        instancia = utils.ler_instancia(caminho)
        for nome_metodo, caminhos in METODOS.items():
            executar = localizar(caminhos)
            for semente in SEMENTES:
                RegistroContado.criados.clear()
                saida = executar(instancia, semente, 1.0)
                (registro,) = RegistroContado.criados
                texto = json.dumps(registro.rastro)
                resultado[f"{nome_metodo}|{nome_instancia}|{semente}"] = {
                    "avaliacoes": saida.avaliacoes,
                    "melhor": saida.melhor_custo,
                    "inicial": saida.melhor_custo_inicial,
                    "rastro": hashlib.sha256(texto.encode()).hexdigest(),
                }
    return resultado


def main() -> None:
    acao, arquivo = sys.argv[1], Path(sys.argv[2])
    atual = medir()
    if acao == "gravar":
        arquivo.write_text(json.dumps(atual, indent=1, sort_keys=True))
        print(f"{len(atual)} rodadas gravadas em {arquivo}")
        return
    referencia = json.loads(arquivo.read_text())
    diferentes = [chave for chave in referencia if referencia[chave] != atual.get(chave)]
    for chave in diferentes:
        print("DIFERENTE", chave, referencia[chave], atual.get(chave))
    print(f"{len(referencia) - len(diferentes)}/{len(referencia)} rodadas idênticas")
    sys.exit(1 if diferentes else 0)


if __name__ == "__main__":
    main()
```

Valores de controle da referência gravada em 2026-12-12 sobre o `0fe2a76` (custo inicial / melhor):

| Chave | Inicial | Melhor |
|---|---|---|
| `gulosa\|I_50\|42` | 45493 | 45493 |
| `grasp\|toy\|42` | 8251 | 8111 |
| `grasp_sa\|I_50\|101` | 36917 | 34929 |
| `grasp_grafos\|I_50\|42` | 33159 | 30469 |
| `grasp_sa_grafos\|I_50\|101` | 34183 | 30060 |
| `grasp_pr_grafos\|I_50\|42` | 33259 | 30133 |
| `ga\|I_50\|42` | 33263 | 31770 |
| `ga_pr\|I_50\|42` | 33263 | 32182 |

Se a sua referência da Etapa 0 não bater com esta tabela, **pare e anote no registro**. O código de
partida não é o esperado.

Nos comandos abaixo, `$RASTRO` é o caminho do script, e `$REF`, o do JSON de referência, ambos no
seu scratchpad. A conferência é sempre:

```bash
PYTHONHASHSEED=0 venv/bin/python $RASTRO conferir $REF   # esperado: "32/32 rodadas idênticas"
```

---

## 7. Etapas

Comandos comuns, sempre a partir da raiz do repositório:

```bash
venv/bin/python -m pytest -q tests/trabalho/codigos
venv/bin/ruff check metaheuristics/trabalho/codigos tests/trabalho/codigos
venv/bin/ruff format metaheuristics/trabalho/codigos tests/trabalho/codigos
PYTHONHASHSEED=0 venv/bin/python $RASTRO conferir $REF
```

Use `git mv` para renomear arquivos e `git rm` para apagar os absorvidos, para preservar o histórico.

### Etapa 0. Preparação

- [x] `git status --short` mostra só o `.DS_Store`, e `git log -1 --format=%h` dá `0fe2a76`, ou um
      commit posterior da usuária que não toque em `codigos/`. Se houver outra coisa, pare e pergunte.
- [x] O `pytest` aprova 21 testes em `tests/trabalho/codigos`, e 278 na suíte inteira
      (`venv/bin/python -m pytest -q`). O `ruff check` e o `ruff format --check` passam.
- [x] Salve o script da seção 6 e rode `gravar` para criar `$REF`. Confira a tabela de controle.
- [x] Rode `conferir` uma vez: 32/32.

**Pronto quando:** a referência está gravada e bate com a tabela de controle.

### Etapa 1. Motor do PR para `path_relinking.py`

- [x] Crie `path_relinking.py` com o bloco "Path relinking" do `utils.py` (`E`, `M`,
      `DISTANCIA_MINIMA_GUIA`, `SolucaoElite`, `reconectar`, `atualizar_elite` e `sortear_guia`) e
      apague o bloco do `utils.py`. Renomeie `E` para `Estado` e `M` para `Movimento` (seção 4).
      Escreva a docstring do módulo conforme a seção 8.
- [x] Atualize as importações do `grasp_pr_grafos.py`, do `ga_pr.py`, do `test_grasp_pr_grafos.py` e
      do `test_utils.py`.
- [x] `git mv tests/trabalho/codigos/test_utils.py tests/trabalho/codigos/test_path_relinking.py`.
- [x] Tire do `utils.py` as importações que ficaram sem uso (`Generic`, `TypeVar`). O ruff aponta.

**Pronto quando:** o `pytest` aprova 21 testes, o ruff passa e o rastro dá 32/32.

### Etapa 2. Grafos para `grasp_grafos.py`, absorvendo o `grasp_sa_grafos.py`

- [x] Mova do `utils.py` para o `grasp_grafos.py` todo o bloco "Graphs" e o bloco de
      `SolucaoLigacoes`, `construir_solucao_ligacoes` e `busca_local_ligacoes`, mais o tipo
      `Ligacoes` e a constante `ALPHA_ARCOS`. Por ora, o `grasp_grafos.py` importa do `utils.py` o
      que ainda está lá: `construir_solucao_grasp`, `propor_fechamento_ou_troca`, `Reparo`,
      `PROBABILIDADE_FECHAMENTO` e `aceita_metropolis`.
- [x] Aplique as renomeações da seção 4: `resolver_rede_transporte` para `fluxo_minimo`,
      `construir_ligacoes_grasp` para `_construir_ligacoes` e `vizinho_ligacoes` para
      `_vizinho_ligacoes`. Use `grep -rn` para achar todos os usos.
- [x] No `grasp_pr_grafos.py` e no `test_grasp_pr_grafos.py`, passe a importar do `grasp_grafos` o
      `Ligacoes`, o `SolucaoLigacoes`, o `busca_local_ligacoes`, o `construir_solucao_ligacoes`, o
      `criar_grafo_conflitos` e o `fluxo_minimo`.
- [x] Tire do `utils.py` as importações que ficaram sem uso (por exemplo, `networkx` e
      `bisect_right`). O ruff aponta.
- [x] Generalize o `busca_local_ligacoes` com `temperatura_inicial: float | None = None`. Com
      `None`, o comportamento é o de hoje. Com um valor, ele reproduz o laço do
      `grasp_sa_grafos._buscar`. O corpo fica assim, e a docstring explica o parâmetro:
      ```python
      usar_sa = temperatura_inicial is not None
      temperatura = temperatura_inicial if usar_sa else 0.0
      for _passo in range(passos):
          if not clientes_com_demanda or (usar_sa and temperatura <= TEMPERATURA_MINIMA):
              break
          novas_ligacoes = _vizinho_ligacoes(...)
          vizinho = (
              None if novas_ligacoes is None
              else fluxo_minimo(instancia, grafo_conflitos, novas_ligacoes)
          )
          if vizinho is not None:
              alocacao_vizinha, abertas_vizinhas, custo_vizinho = vizinho
              registro.registrar(custo_vizinho, alocacao_vizinha, abertas_vizinhas)
              variacao_custo = custo_vizinho - custo_atual
              aceita = (
                  aceita_metropolis(variacao_custo, temperatura, gerador_aleatorio)
                  if usar_sa
                  else variacao_custo < 0
              )
              if aceita:
                  ligacoes = novas_ligacoes
                  alocacao, abertas = alocacao_vizinha, abertas_vizinhas
                  custo_atual = custo_vizinho
          if usar_sa:
              temperatura *= FATOR_RESFRIAMENTO
      ```
      Atenção: no GRASP + SA com grafos, a temperatura esfria **em todo passo**, mesmo quando não há
      vizinho ou o fluxo é inviável. É o que o código de hoje faz, e o rastro confere isso.
      `TEMPERATURA_MINIMA` e `FATOR_RESFRIAMENTO` ainda estão no `grasp_sa_grafos.py`. Nesta etapa,
      defina-os temporariamente no `grasp_grafos.py`, com os mesmos valores (1e-12 e 0,97). A Etapa 3
      os troca pela importação do `grasp.py`.
- [x] Una os dois laços em `_buscar(instancia, semente, registro, *, usar_sa: bool)`. A cada
      reinício, ele usa `construir_solucao_ligacoes`, registra a solução inicial e chama
      `busca_local_ligacoes(..., temperatura_inicial=TEMPERATURA_INICIAL if usar_sa else None)`.
      Confira, no `grasp_sa_grafos._buscar` atual, que `construir_ligacoes_grasp` seguido de
      `resolver_rede_transporte` faz as mesmas chamadas que `construir_solucao_ligacoes`. Faz, mas
      é o rastro que confirma.
- [x] Crie `executar_grasp_sa_grafos` no `grasp_grafos.py`, passando
      `functools.partial(_buscar, usar_sa=True)` ao `executar_rodada`, e faça o mesmo com
      `usar_sa=False` no `executar_grasp_grafos`.
- [x] Mova a constante `TEMPERATURA_INICIAL` e apague o `grasp_sa_grafos.py` com
      `git rm metaheuristics/trabalho/codigos/grasp_sa_grafos.py`.
- [x] Mova o teste de `test_grasp_sa_grafos.py` para o `test_grasp_grafos.py`, importando
      `executar_grasp_sa_grafos` do `grasp_grafos`, e apague o arquivo com `git rm`.

**Pronto quando:** o `pytest` aprova 21 testes, o ruff passa e o rastro dá 32/32 (atenção a
`grasp_grafos`, `grasp_sa_grafos` e `grasp_pr_grafos`).

### Etapa 3. Parte matricial para `grasp.py`, absorvendo o `grasp_sa.py`

- [x] Mova do `utils.py` para o `grasp.py`:
  - `ALPHA_CONSTRUCAO`, `escolher_da_lista_restrita` e `construir_solucao_grasp`;
  - todo o bloco "Matrix neighbourhood", com as constantes `PROBABILIDADE_FECHAMENTO`,
    `AMOSTRA_ORIGENS`, `AMOSTRA_DESTINOS` e `MAXIMO_TENTATIVAS_TRANSFERENCIA`;
  - o bloco "Simulated annealing" (`aceita_metropolis`).

  O `grasp.py` importa do `utils.py` o que ainda está lá: `construir_alocacao` e
  `facilidades_abertas_por_razao`.
- [x] Aplique as renomeações: `propor_fechamento_ou_troca` para `fechar_ou_trocar`,
      `escolher_da_lista_restrita` para `_escolher_da_lista_restrita` e `vizinho_matricial` para
      `_vizinho_matricial`.
- [x] Crie `notas_grasp` extraindo o cálculo que hoje está dentro de `escolher_da_lista_restrita`,
      sem mudar a expressão:
      ```python
      def notas_grasp(
          instancia: Instancia,
          cliente: int,
          candidatas: VetorInteiro,
          residual: VetorInteiro,
      ) -> NDArray[np.float64]:
          """Score of each candidate in the GRASP restricted candidate list.

          The score is the transport cost to the customer plus, while the
          facility is still unused, its fixed cost divided by its capacity.
          ...
          """
          capacidades = instancia.capacidades[candidatas]
          primeiro_uso = residual[candidatas] == capacidades
          return (
              instancia.custos_transporte[cliente, candidatas]
              + instancia.custos_fixos[candidatas] * primeiro_uso / capacidades
          )
      ```
      O `_escolher_da_lista_restrita` passa a chamar `notas_grasp` e mantém o resto (mín, máx,
      lista e `gerador_aleatorio.choice(lista_restrita.tolist())`).
- [x] Mova `FATOR_TEMPERATURA_INICIAL`, `FATOR_RESFRIAMENTO` e `TEMPERATURA_MINIMA` do `grasp_sa.py`.
      Una `PASSOS_BUSCA_LOCAL` e `PASSOS_RECOZIMENTO` (os dois valem 120) em `PASSOS_BUSCA_LOCAL`.
- [x] Una os dois laços em `_buscar(instancia, semente, registro, *, usar_sa: bool)`, conforme o
      Algoritmo 3:
      ```python
      temperatura = FATOR_TEMPERATURA_INICIAL * custo_atual
      for _passo in range(PASSOS_BUSCA_LOCAL):
          if usar_sa and temperatura <= TEMPERATURA_MINIMA:
              break
          vizinho = _vizinho_matricial(instancia, alocacao, abertas, gerador_aleatorio)
          if vizinho is None:
              break
          alocacao_vizinha, abertas_vizinhas = vizinho
          custo_vizinho = registro.avaliar(instancia, alocacao_vizinha, abertas_vizinhas)
          variacao_custo = custo_vizinho - custo_atual
          aceita = (
              aceita_metropolis(variacao_custo, temperatura, gerador_aleatorio)
              if usar_sa
              else variacao_custo < 0
          )
          if aceita:
              alocacao, abertas = alocacao_vizinha, abertas_vizinhas
              custo_atual = custo_vizinho
          if usar_sa:
              temperatura *= FATOR_RESFRIAMENTO
      ```
      Aqui a temperatura só esfria depois de um vizinho avaliado, como hoje. Sem vizinho, o laço
      termina.
- [x] Crie `executar_grasp_sa` no `grasp.py`, com `partial(_buscar, usar_sa=True)`, e apague o
      `grasp_sa.py` com `git rm`.
- [x] No `grasp_grafos.py`, troque as importações temporárias do `utils.py` e as constantes
      provisórias da Etapa 2 por importações do `grasp.py`: `construir_solucao_grasp`,
      `fechar_ou_trocar`, `Reparo`, `PROBABILIDADE_FECHAMENTO`, `aceita_metropolis`,
      `FATOR_RESFRIAMENTO`, `TEMPERATURA_MINIMA` e `ALPHA_CONSTRUCAO`. Defina
      `ALPHA_ARCOS = ALPHA_CONSTRUCAO`, com a docstring
      `"""Width α of the restricted list of new links; the same α as Section 6.1."""`. O valor
      continua 0,05.
- [x] Mova o teste de `test_grasp_sa.py` para o `test_grasp.py` e apague o arquivo com `git rm`.

**Pronto quando:** o `pytest` aprova 21 testes, o ruff passa e o rastro dá 32/32.

### Etapa 4. Construção e gulosa para `construtiva.py`

- [x] `git mv metaheuristics/trabalho/codigos/gulosa.py metaheuristics/trabalho/codigos/construtiva.py`.
- [x] Mova do `utils.py` para o `construtiva.py` o `EscolhaFacilidade`, o `construir_alocacao` e o
      `facilidades_abertas_por_razao`. O bloco "Greedy construction" sai inteiro do `utils.py`. O
      `construir_solucao_grasp` já foi para o `grasp.py` na Etapa 3.
- [x] Atualize as importações do `grasp.py`, do `grasp_grafos.py`, do `grasp_pr_grafos.py` e do
      `ga.py` (`construir_alocacao`).
- [x] `git mv tests/trabalho/codigos/test_gulosa.py tests/trabalho/codigos/test_construtiva.py` e
      atualize a importação. O nome da função de teste continua
      `test_gulosa__toy_retorna_solucao_viavel`.

**Pronto quando:** o `pytest` aprova 21 testes, o ruff passa e o rastro dá 32/32.

### Etapa 5. GA na ordem do artigo, usando `notas_grasp`

- [x] No `_escolher_com_favorita`, troque as linhas que calculam `capacidades`, `ainda_sem_uso` e
      `notas` por `notas = notas_grasp(instancia, cliente, candidatas, residual)`, importado do
      `grasp.py`. A expressão é a mesma, e o rastro confere.
- [x] Reordene o arquivo conforme a seção 5 e a lista do `ga.py` na seção 8:
  - constantes;
  - tipos: `Cromossomo`, `Individuo`, `Intensificacao`, `Preferencias`, `Fase` e `FASES`;
  - blocos: decodificação, população inicial, operadores e fases;
  - laço `evoluir` e `avaliar_cromossomo`;
  - `executar_ga`.

  Não mude nenhuma linha dentro das funções.

**Pronto quando:** o `pytest` aprova 21 testes, o ruff passa e o rastro dá 32/32 (atenção a `ga` e
`ga_pr`).

### Etapa 6. Nomes de uma letra no PR e nos testes

- [x] No `grasp_pr_grafos.py`:
  - `diferencas_ligacoes(a, b)` e `distancia_ligacoes(a, b)` passam a
    `(primeiras_ligacoes, segundas_ligacoes)`;
  - os pares `x, y` dos laços passam a `clientes_na_primeira, clientes_na_segunda`.
- [x] No `ga_pr.py`:
  - `diferencas_cromossomos(a, b)` e `distancia_cromossomos(a, b)` passam a `(primeiro, segundo)`;
  - nas compreensões, `x, y` passam a `favorita_no_primeiro, favorita_no_segundo` e
    `cliente_no_primeiro, cliente_no_segundo`.
- [x] Atualize as docstrings correspondentes. Hoje elas dizem `a, b : Ligacoes`: escreva uma entrada
      por parâmetro.
- [x] Nos testes (`test_path_relinking.py`, `test_grasp_pr_grafos.py` e `test_ga_pr.py`), troque
      `a`, `b` e `c` por `ponta_a`, `ponta_b` e `ponta_c` (como os parâmetros de `reconectar`), e
      `x`, `y` por nomes descritivos. Nos auxiliares `_diferencas`, `_aplicar` e `_distancia`, use
      `primeiro` e `segundo`.
- [x] Rode a verificação AST da Etapa 8. Ela não deve listar nenhum nome de uma letra, salvo `_`.

**Pronto quando:** o `pytest` aprova 21 testes, o ruff passa, o rastro dá 32/32 e o AST não acusa
letras soltas.

### Etapa 7. Docstrings de módulo, cabeçalhos de bloco e `__init__.py`

- [x] Escreva a docstring de cada módulo com o modelo da seção 5 e a lista de correspondência da
      seção 8.
- [x] Organize os cabeçalhos `# ---` de cada arquivo com os títulos da seção 8, e a ordem com a
      seção 5. Só mova funções inteiras. Não mude o corpo delas.
- [x] Reescreva a docstring do `utils.py`. Ela passa a descrever só a definição do problema
      (Seção 3) e o protocolo da rodada (Seção 8.1), e remete aos outros módulos.
- [x] Reescreva a docstring do `__init__.py` como um índice:
      ```
      Article section                                   Module            Public entry points
      3   Definição do Problema                         utils             Instancia, ler_instancia, custo_solucao, erros_da_solucao
      5   Heurística Construtiva                        construtiva       executar_gulosa
      6.1 GRASP e GRASP com Simulated Annealing         grasp             executar_grasp, executar_grasp_sa
      6.2 GRASP com Grafos, com e sem SA                grasp_grafos      executar_grasp_grafos, executar_grasp_sa_grafos
      7   Metaheurística Populacional                   ga                executar_ga
      8.1 Instâncias e Protocolo                        utils             executar_rodada, RegistroRodada
      —   Path relinking (Section 9, future work)       path_relinking    engine shared by:
                                                        grasp_pr_grafos   executar_grasp_pr_grafos
                                                        ga_pr             executar_ga_pr
      ```
      Ajuste a largura para caber em 85 colunas (por exemplo, uma linha por módulo, com as funções na
      linha de baixo).

**Pronto quando:** o `pytest` aprova 21 testes, o ruff passa e o rastro dá 32/32.

### Etapa 8. Conferência final

- [x] `pytest`: 21 testes aprovados, com os mesmos nomes de função de teste de antes
      (`venv/bin/python -m pytest --collect-only -q tests/trabalho/codigos`).
- [x] O `ruff check` e o `ruff format --check` passam.
- [x] O rastro dá 32/32.
- [x] A suíte inteira (`venv/bin/python -m pytest -q`) aprova o mesmo número de testes da Etapa 0
      (278 em 2026-12-12).
- [x] Verificação AST de tipos, docstrings e nomes, que não deve imprimir nada:
      ```bash
      venv/bin/python - <<'EOF'
      import ast, pathlib
      arquivos = sorted(pathlib.Path("metaheuristics/trabalho/codigos").glob("*.py"))
      arquivos += sorted(pathlib.Path("tests/trabalho/codigos").glob("*.py"))
      for arquivo in arquivos:
          arvore = ast.parse(arquivo.read_text())
          for no in ast.walk(arvore):
              if isinstance(no, ast.FunctionDef):
                  argumentos = no.args.args + no.args.kwonlyargs
                  sem_tipo = [
                      argumento.arg
                      for argumento in argumentos
                      if argumento.arg != "self" and argumento.annotation is None
                  ]
                  if sem_tipo or no.returns is None:
                      print(arquivo.name, no.name, "sem tipo", sem_tipo)
                  if "tests" not in str(arquivo) and not ast.get_docstring(no):
                      print(arquivo.name, no.name, "sem docstring")
              if isinstance(no, ast.arg) and len(no.arg) == 1:
                  print(arquivo.name, "argumento de uma letra:", no.arg, no.lineno)
              if (isinstance(no, ast.Name) and isinstance(no.ctx, ast.Store)
                      and len(no.id) == 1 and no.id != "_"):
                  print(arquivo.name, "variável de uma letra:", no.id, no.lineno)
      EOF
      ```
      Atenção: hoje, as funções auxiliares dos testes (`_diferencas` etc.) e o `avaliar` interno dos
      testes não têm docstring. A checagem de docstring ignora `tests/`.
- [x] Nenhum nome antigo sobrou:
      ```bash
      grep -rn "propor_fechamento_ou_troca\|resolver_rede_transporte\|construir_ligacoes_grasp\|vizinho_matricial\|vizinho_ligacoes\|escolher_da_lista_restrita\|PASSOS_RECOZIMENTO\|grasp_sa_grafos import\|codigos.grasp_sa import\|codigos.gulosa import\|TypeVar(\"E\")\|TypeVar(\"M\")" metaheuristics/trabalho/codigos tests/trabalho/codigos
      ```
      Só podem aparecer os nomes com `_` na frente (`_vizinho_matricial`,
      `_escolher_da_lista_restrita` e `_vizinho_ligacoes`).
- [x] Nenhum arquivo importa um nome com `_` de outro módulo:
      `grep -rn "import _" metaheuristics/trabalho/codigos tests/trabalho/codigos` não deve achar
      nada.
- [x] `git status --short`. O esperado é:
  - **modificados:** `__init__.py`, `utils.py`, `grasp.py`, `grasp_grafos.py`, `ga.py`,
    `grasp_pr_grafos.py`, `ga_pr.py`, `test_grasp.py`, `test_grasp_grafos.py`,
    `test_grasp_pr_grafos.py`, `test_ga_pr.py` e talvez `test_ga.py`;
  - **renomeados:** `gulosa.py` → `construtiva.py`, `test_gulosa.py` → `test_construtiva.py` e
    `test_utils.py` → `test_path_relinking.py`;
  - **novo:** `path_relinking.py`;
  - **apagados:** `grasp_sa.py`, `grasp_sa_grafos.py`, `test_grasp_sa.py` e
    `test_grasp_sa_grafos.py`;
  - fora isso, só o `.DS_Store`.
- [x] Anote no registro as linhas de cada arquivo (`wc -l metaheuristics/trabalho/codigos/*.py`).
- [x] Avise a usuária, em português, do que mudou. Pergunte se ela quer commit, que iria direto na
      `main`, sem push, a menos que ela peça.

---

## 8. Conteúdo de cada arquivo, na ordem do artigo

As listas abaixo são, ao mesmo tempo, a ordem dos blocos no arquivo e a lista de correspondência da
docstring do módulo. Os títulos entre parênteses são os cabeçalhos `# ---`.

### `utils.py`: Seção 3 (`sec:definicao_problema`) e Seção 8.1 (`subsec:protocolo`)

1. **Instance (Section 3).** `VetorInteiro`, `Alocacao`, `Instancia` (d_i → `demandas`, C_j →
   `capacidades`, f_j → `custos_fixos`, c_ij → `custos_transporte`, P → `pares_conflitantes`),
   `_validar_instancia`, `ler_instancia` e os `_extrair_*`.
2. **Solution (Section 3).** `facilidades_usadas` (y_j: "abre só as facilidades que receberam algum
   envio", última linha do Algoritmo 1), `custo_solucao` (objetivo) e `erros_da_solucao` (as quatro
   condições de viabilidade do segundo parágrafo da Seção 3).
3. **Run protocol (Section 8.1).** `FimDaRodada`, `ResultadoRodada` (BIni → `melhor_custo_inicial`,
   Best → `melhor_custo`, como na Seção 8.3), `RegistroRodada`, `Busca` e `executar_rodada`. As
   rodadas param pelo tempo, sem limite de avaliações.

### `construtiva.py`: Seção 5 (`sec:construtiva`)

1. **Construction used by every method (Algorithm 1).** `EscolhaFacilidade` ("regra de escolha da
   facilidade, definida por cada método") e `construir_alocacao` (\Construir).
2. **Initial facilities D⁰ (Algorithm 2).** `facilidades_abertas_por_razao`: as facilidades em ordem
   crescente de f_j/C_j, até cobrir a demanda total.
3. **Choice rule of the greedy heuristic (Algorithm 2, "Regra de escolha"; Figure 1).**
   `_escolher_menor_transporte` (primeira tentativa, sem ruído) e `_escolher_com_ruido` (ruído entre
   0 e 30: `RUIDO_MAXIMO`).
4. **Customer order (Algorithm 2).** A ordem prioritária (conflitos, depois demanda), montada no
   `_buscar`, e `_ordem_aleatoria` (múltipla de 3: demanda com desempate aleatório; senão, ordem
   aleatória).
5. **Multi-start greedy heuristic (Algorithm 2).** `FRACAO_ABERTURA_MINIMA` ("no primeiro terço do
   tempo"), `_buscar` e `executar_gulosa`.

### `grasp.py`: Seção 6.1 (`subsec:grasp_sa`)

1. **Restricted candidate list (Algorithm 3, "Regra de escolha"; Figure 2a).** `ALPHA_CONSTRUCAO`
   (α), `notas_grasp` (c_ij + f_j/C_j enquanto a facilidade não foi usada),
   `_escolher_da_lista_restrita` (mín + α(máx − mín)) e `construir_solucao_grasp` (\Construir com
   ordem aleatória).
2. **Transfer and swap (Algorithm 3, \Vizinho; Figure 2b).** `MAXIMO_TENTATIVAS_TRANSFERENCIA` e
   `_propor_transferencia_ou_troca`.
3. **Close or replace a facility (Algorithm 3, \FecharOuTrocar; Figure 2b).**
   `PROBABILIDADE_FECHAMENTO` (0,25), `AMOSTRA_ORIGENS` (4), `AMOSTRA_DESTINOS` (8), `Reparo`,
   `fechar_ou_trocar`, `_escolher_reposicao` e `_reparar_fechamento` ("reparo guloso").
4. **Neighbour of a local search step (Algorithm 3).** `PASSOS_BUSCA_LOCAL` (120) e
   `_vizinho_matricial` (fechamento ou troca com chance 0,25, senão transferência ou troca).
5. **Acceptance (Algorithm 3; Figure 2c).** `FATOR_TEMPERATURA_INICIAL` (τ = 5%),
   `FATOR_RESFRIAMENTO` (β = 0,97), `TEMPERATURA_MINIMA` e `aceita_metropolis` (e^{−Δ/T}).
6. **GRASP and GRASP + SA (Algorithm 3).** `_buscar(..., usar_sa)` (os ramos "se for o GRASP" e "se
   for o GRASP + SA"), `executar_grasp` e `executar_grasp_sa`.

### `grasp_grafos.py`: Seção 6.2 (`subsec:grasp_sa_grafos`)

1. **Links and conflict graph (Algorithm 4, "Configuração").** `Ligacoes` (A, com um A_j por
   facilidade) e `criar_grafo_conflitos` (G_c, definido na Seção 3).
2. **Min-cost flow (Algorithm 4, "Avaliação"; Figure 4).** `fluxo_minimo` (\FluxoMinimo,
   `network_simplex`).
3. **Initial links (Algorithm 4; Figure 4a and 4b).** `ALPHA_ARCOS` (= `ALPHA_CONSTRUCAO`, "com o
   mesmo α"), `_ArcosCandidatos`, `_construir_ligacoes`, `SolucaoLigacoes` e
   `construir_solucao_ligacoes`.
4. **Moves on A_j (Algorithm 4; Figure 4c).** `_propor_ligacoes` (fechamento 1/5, remoção 1/5,
   inclusão 3/5).
5. **Close or replace on the links (Algorithm 4, "Fechamento ou troca").** `_reparar_ligacoes`, que
   usa `grasp.fechar_ou_trocar`.
6. **Neighbour and local search (Algorithm 4; Figure 4d and 4e).** `PASSOS_BUSCA_LOCAL` (80),
   `TEMPERATURA_INICIAL` (T₀ = 100), `_vizinho_ligacoes` e `busca_local_ligacoes`, que importa β e
   o critério do `grasp.py`.
7. **GRASP with graphs, with and without SA (Algorithm 4).** `_buscar(..., usar_sa)`,
   `executar_grasp_grafos` e `executar_grasp_sa_grafos`.

### `ga.py`: Seção 7 (`sec:populacional`)

Constantes, na ordem do artigo: `SEM_FAVORITA`, `BONUS_FAVORITA` (b = 4), `TAMANHO_POPULACAO`
(N = 32), `JANELA_INICIAL_FAVORITAS` (12), `PROBABILIDADE_LISTA_POR_NOTA` (75%),
`ESTAGNACAO_PARA_IMIGRANTES` (25), `ACRESCIMO_IMIGRANTES` (8 pontos) e `TAXA_MAXIMA_IMIGRANTES`
(30%).

Tipos: `Cromossomo`, `Individuo`, `Intensificacao` (gancho do `ga_pr`, fora do artigo),
`Preferencias`, `Fase` e `FASES`.

1. **Decoding (Algorithm 5, "Decodificação"; Figure 6b and 6c).** `_decodificar` (\Construir com
   todas as facilidades e a ordem do cromossomo) e `_escolher_com_favorita` (a nota do GRASP,
   `grasp.notas_grasp`, e o bônus da favorita).
2. **Initial population (Algorithm 5; Section 7, third paragraph).** `_calcular_preferencias`,
   `_favorita_aleatoria` e `_gerar_cromossomo`.
3. **Operators (Figure 7b and 7c).** `_torneio` (\Torneio), `_cruzar` (\Cruzar) e `_mutar`
   (\Mutar).
4. **Phases (Algorithm 5, "Fases"; Figure 7d).** `_indice_fase`.
5. **Genetic algorithm (Algorithm 5; Figure 7a).** `avaliar_cromossomo` ("cromossomos que não geram
   uma solução completa são descartados"), `evoluir` (elitismo, imigrantes e aumento da taxa na
   estagnação) e `executar_ga`.

### `path_relinking.py`: fora do artigo

Docstring: "Mixed path relinking engine shared by `grasp_pr_grafos` and `ga_pr`. Not described in
the article, whose Section 9 lists path relinking as future work." Depois, mantenha os blocos na
ordem atual: tipos, `SolucaoElite`, `reconectar`, `atualizar_elite` e `sortear_guia`.

### `grasp_pr_grafos.py` e `ga_pr.py`

Mantêm a ordem e as docstrings atuais. Acrescente à docstring do módulo uma linha dizendo que o
método não está no artigo e que estende `grasp_grafos` (Seção 6.2) ou `ga` (Seção 7).

---

## 9. Armadilhas conhecidas

- **Importação circular.** Se você mover a construção (Etapa 4) antes do GRASP e dos grafos
  (Etapas 2 e 3), o `utils.py` passa a importar do `construtiva.py`, que importa do `utils.py`. Siga
  a ordem das etapas.
- **Gerador aleatório.** Qualquer chamada a mais ou a menos de `gerador_aleatorio` (inclusive por
  avaliar uma expressão `a or b` em outra ordem) muda o rastro. Nos laços unidos, não chame
  `aceita_metropolis` quando `usar_sa` for falso. Ele só usa o gerador quando Δ > 0, e mesmo assim
  não deve ser chamado no GRASP puro.
- **Resfriamento.** No GRASP + SA matricial, a temperatura esfria só depois de um vizinho avaliado.
  No GRASP + SA com grafos, ela esfria em todo passo. Os dois esboços das Etapas 2 e 3 já respeitam
  isso.
- **`busca_local_ligacoes` com SA devolve a solução *atual*, não a melhor.** Hoje o retorno não é
  usado no SA, e a melhor fica no `registro`. Diga isso na docstring.
- **`executar_rodada` e `RegistroRodada` ficam no `utils.py`.** O script de rastro depende disso.
- **Anotações e ordem.** Sem `from __future__ import annotations`, uma classe usada numa anotação
  tem de estar definida antes. Ao reordenar o `ga.py`, mantenha as dataclasses no topo.
- **Testes com o mesmo nome de arquivo.** `tests/trabalho/` já tem `test_gulosa.py` e
  `test_grasp.py`. O `__init__.py` em `tests/trabalho/codigos/` evita o conflito no pytest, então
  não o apague.
- **ruff.** Linha de 85 colunas e importações de um nome por linha. Rode o `ruff format` depois de
  cada etapa.

---

## 10. Registro de progresso

| Data | Etapa | Situação | Notas (comandos, saídas, números) |
|---|---|---|---|
| 2026-12-12 | Planejamento | concluído | Plano escrito sobre o commit `0fe2a76`, com as decisões D1–D9 da usuária. O script de rastro foi testado: 32/32 idênticas em duas execuções, com `PYTHONHASHSEED` 0 e 123, em cerca de 28 s. No ponto de partida, 21 testes aprovados e ruff limpo. Nenhum código alterado. |
| 2026-12-12 | 0 — Preparação | aguardando decisão | `git rev-parse --short HEAD`: `0fe2a76`. Durante a preparação, `git status --short` passou a mostrar `M metaheuristics/trabalho/codigos/ga_pr.py` e `M metaheuristics/trabalho/codigos/grasp_pr_grafos.py`, além do `.DS_Store`, deste plano e de um script não rastreado em `servidor/`. O diff mostra alterações na seleção de elite do GA + PR e na reutilização da alocação do GRASP + PR. `pytest` no pacote: 21 aprovados. `ruff check` e `ruff format --check`: aprovados no estado inicial. |
| 2026-12-12 | 0 — Tabela de controle | divergência | A suíte inteira aprovou 278 testes. O comando `gravar` registrou 32 rodadas. Sete dos oito controles bateram. Para `ga_pr\|I_50\|42`, o rastro observado deu inicial **33263** e melhor **31995**. A tabela do commit `0fe2a76` registra inicial **33263** e melhor **32182**. A implementação está pausada pela condição da seção 6. |
| 2026-12-12 | 0 — Nova referência | concluído | A refatoração parte das alterações locais do PR. `gravar` com `PYTHONHASHSEED=0` registrou 32 rodadas. `conferir` com `PYTHONHASHSEED=123` confirmou 32/32. O controle local do GA + PR acima substitui a referência do commit nesta execução. A suíte inteira aprovou 278 testes e o Ruff aprovou os 21 arquivos do pacote e dos testes. |
| 2026-12-12 | 1 — Renomeação | bloqueio de permissão | `git mv` no ambiente padrão retornou `fatal: Unable to create '.../.git/index.lock': Operation not permitted`. |
| 2026-12-12 | 1 — Motor do PR para `path_relinking.py` | concluído | O ambiente com aprovação automática permitiu o git mv. Ruff check e format passaram nos 22 arquivos. Pytest aprovou 21 testes, e o rastro confirmou 32/32 rodadas idênticas. |
| 2026-12-12 | 2 — Grafos para `grasp_grafos.py`, absorvendo o `grasp_sa_grafos.py` | concluído | Ruff check e format passaram nos 20 arquivos. Pytest aprovou 21 testes, e o rastro confirmou 32/32 rodadas idênticas, incluindo os métodos com grafos e PR. |
| 2026-12-12 | 3 — Parte matricial para `grasp.py`, absorvendo o `grasp_sa.py` | concluído | Ruff check e format passaram nos 18 arquivos. Pytest aprovou 21 testes, e o rastro confirmou 32/32 rodadas idênticas após unificar os laços matriciais. |
| 2026-12-12 | 4 — Construção e gulosa para `construtiva.py` | concluído | As duas renomeações foram registradas com git mv. Ruff check e format passaram nos 18 arquivos. Pytest aprovou 21 testes, e o rastro confirmou 32/32 rodadas idênticas. |
| 2026-12-12 | 5 — GA na ordem do artigo, usando `notas_grasp` | concluído | O GA passou a usar notas_grasp. Ruff check e format passaram nos 18 arquivos. Pytest aprovou 21 testes, e o rastro confirmou 32/32 rodadas idênticas, incluindo GA e GA + PR. |
| 2026-12-12 | 6 — Nomes de uma letra no PR e nos testes | concluído | AST sem saídas para tipos, docstrings e nomes de uma letra. Ruff check e format passaram nos 18 arquivos. Pytest aprovou 21 testes, e o rastro confirmou 32/32 rodadas idênticas. |
| 2026-12-12 | 7 — Docstrings de módulo, cabeçalhos de bloco e `__init__.py` | ajuste necessário | A auditoria de largura apontou AssertionError em ga.py, linha 209, na docstring de _escolher_com_favorita. A primeira tentativa de registrar a saída retornou ValueError: too many values to unpack (expected 3), pois a situação tinha duas palavras sem aspas no comando. |
| 2026-12-12 | 7 — Docstrings de módulo, cabeçalhos de bloco e `__init__.py` | concluído | Docstrings, cabeçalhos e índice organizados pelas seções do artigo. Todas as linhas ficaram em até 85 colunas. Ruff check e format passaram nos 18 arquivos, 21 testes foram aprovados e 32/32 rodadas tiveram rastros idênticos. |
| 2026-12-12 | 8 — Conferência final | concluído | Suíte inteira: 278 testes aprovados (27,11 s). Os 21 testes do pacote passaram e têm os mesmos nomes. Ruff check e format --check passaram nos 18 arquivos. Rastro final: 32/32 idênticas à referência local. AST sem saída e buscas sem nomes obsoletos ou importações privadas. Importações entre módulos, RegistroRodada, executar_rodada e lógica local do PR conferidos. git diff --check passou para as mudanças locais e as registradas no índice. git status apresentou os arquivos da refatoração, este plano, o .DS_Store original e os dois arquivos não rastreados em servidor/. |
| 2026-12-12 | 8 — Contagem por arquivo | concluído | Resultado de `wc -l`: `__init__.py` (19), `construtiva.py` (358), `ga.py` (688), `ga_pr.py` (238), `grasp.py` (722), `grasp_grafos.py` (754), `grasp_pr_grafos.py` (241), `path_relinking.py` (197), `utils.py` (625). Total de **3842 linhas**. |

## 11. Path Relinking no artigo final

O arquivo `Metaheuristica_artigoFINAL.pdf` passou a descrever o PR na Seção 7 e nos pseudocódigos
do Apêndice A. As referências abaixo atualizam a correspondência do PR da seção 8 deste plano.
O índice identifica qual versão do artigo é usada em cada linha.

| Seção do artigo final | Módulo | Correspondência |
|---|---|---|
| 7 — Path-Relinking | `path_relinking.py` | Lista elite, seleção da guia e reconexão mista (Algoritmo 4) |
| 7.1 — Path-relinking aplicado ao GRASP | `grasp_pr_grafos.py` | Representação por ligações, fluxo de custo mínimo e nova busca local (Algoritmo 2) |
| 7.2 — Path-relinking aplicado ao Algoritmo Genético | `ga_pr.py` | Representação por cromossomos, atualização da elite e intensificação a cada 20 gerações (Algoritmo 3) |

O GRASP sorteia a guia da lista elite existente e oferece as candidatas do reinício depois da
tentativa de reconexão. O Algoritmo 2 do PDF apresenta a oferta do ótimo local antes do sorteio.
A organização do código preserva a ordem de execução usada nos experimentos.

Em 2026-12-13 passaram os 278 testes da suíte, `ruff check`, `ruff format --check`
e a verificação AST. A conferência repetiu 32/32 rodadas idênticas à referência local.
Para acompanhar a renomeação local de `verificar_prazo` para `verificar_tempo_limite`, o
registro de teste recebeu em memória o nome novo como alias do mesmo método de parada.

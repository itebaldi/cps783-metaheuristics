"""Monta a figura do AG do artigo final a partir de dois diagramas do resumido.

Junta o painel (a) de ``diagrams/ga_cromossomo.excalidraw.png`` (o cromossomo)
com os painéis (b) e (c) de ``diagrams/ga_operadores.excalidraw.png``
(cruzamento e mutação), na mesma escala, e grava
``diagrams/ga_cromossomo_operadores.png``. As letras dos painéis já ficam em
sequência (a, b, c).

Uso, a partir de ``relatorio/``::

    python3 scripts/compor_figura_ga.py
"""

from pathlib import Path

from PIL import Image

DIAGRAMAS = Path(__file__).resolve().parent.parent / "diagrams"
SAIDA = DIAGRAMAS / "ga_cromossomo_operadores.png"

# Um pixel conta como fundo quando seu tom de cinza passa deste valor.
LIMIAR_BRANCO = 235
# Espaço, em pixels, entre as duas linhas de painéis e em volta da figura.
MARGEM = 60
# Faixas mais estreitas que isso são ruído, não painéis.
LARGURA_MINIMA = 40


def _brancas(imagem: Image.Image, ao_longo_de: str, inicio: int = 0, fim: int | None = None) -> set[int]:
    """Índices das linhas (``"y"``) ou colunas (``"x"``) só com fundo.

    Para colunas, considera apenas a faixa de linhas ``inicio``..``fim``.
    A amostragem de 3 em 3 pixels basta para as bordas tracejadas.
    """
    cinza = imagem.convert("L")
    px = cinza.load()
    if ao_longo_de == "y":
        return {
            y
            for y in range(cinza.height)
            if all(px[x, y] > LIMIAR_BRANCO for x in range(0, cinza.width, 3))
        }
    fim = cinza.height if fim is None else fim
    return {
        x
        for x in range(cinza.width)
        if all(px[x, y] > LIMIAR_BRANCO for y in range(inicio, fim, 3))
    }


def _faixas(brancas: set[int], total: int) -> list[tuple[int, int]]:
    """Intervalos de conteúdo entre os índices de fundo."""
    faixas, inicio = [], None
    for i in range(total):
        if i not in brancas and inicio is None:
            inicio = i
        elif i in brancas and inicio is not None:
            faixas.append((inicio, i))
            inicio = None
    if inicio is not None:
        faixas.append((inicio, total))
    return [f for f in faixas if f[1] - f[0] > LARGURA_MINIMA]


def _painel_cromossomo(imagem: Image.Image) -> Image.Image:
    """Painel (a): primeira linha de painéis, primeira coluna."""
    y0, y1 = _faixas(_brancas(imagem, "y"), imagem.height)[0]
    x0, x1 = _faixas(_brancas(imagem, "x", y0, y1), imagem.width)[0]
    return imagem.crop((x0, y0, x1, y1))


def _paineis_operadores(imagem: Image.Image) -> Image.Image:
    """Painéis (b) e (c): a linha de painéis que passa pelo meio da imagem.

    As bordas tracejadas podem partir a linha de cima em duas faixas, por
    isso a linha é escolhida pela posição, e não pelo índice.
    """
    meio = imagem.height * 0.55
    y0, y1 = next(
        f for f in _faixas(_brancas(imagem, "y"), imagem.height) if f[0] < meio < f[1]
    )
    colunas = _faixas(_brancas(imagem, "x", y0, y1), imagem.width)
    return imagem.crop((colunas[0][0], y0, colunas[-1][1], y1))


def main() -> None:
    cromossomo = Image.open(DIAGRAMAS / "ga_cromossomo.excalidraw.png").convert("RGB")
    operadores = Image.open(DIAGRAMAS / "ga_operadores.excalidraw.png").convert("RGB")
    a = _painel_cromossomo(cromossomo)
    bc = _paineis_operadores(operadores)

    largura = max(a.width, bc.width)
    tela = Image.new(
        "RGB",
        (largura + 2 * MARGEM, a.height + bc.height + 3 * MARGEM),
        "white",
    )
    tela.paste(a, (MARGEM + (largura - a.width) // 2, MARGEM))
    tela.paste(bc, (MARGEM + (largura - bc.width) // 2, 2 * MARGEM + a.height))
    tela.save(SAIDA)
    print(f"{SAIDA.name}: {tela.size[0]}x{tela.size[1]} px")


if __name__ == "__main__":
    main()

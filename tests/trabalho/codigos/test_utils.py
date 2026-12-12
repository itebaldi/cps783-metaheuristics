import random

from metaheuristics.trabalho.codigos.utils import SolucaoElite
from metaheuristics.trabalho.codigos.utils import atualizar_elite
from metaheuristics.trabalho.codigos.utils import reconectar
from metaheuristics.trabalho.codigos.utils import sortear_guia

Bits = tuple[int, ...]


def _diferencas(a: Bits, b: Bits) -> list[int]:
    return [indice for indice, (x, y) in enumerate(zip(a, b)) if x != y]


def _aplicar(corrente: Bits, alvo: Bits, indice: int) -> Bits:
    return corrente[:indice] + (alvo[indice],) + corrente[indice + 1 :]


def _distancia(a: Bits, b: Bits) -> int:
    return len(_diferencas(a, b))


def test_reconectar__devolve_a_melhor_intermediaria() -> None:
    a = SolucaoElite((0, 0, 0, 0), 0)
    b = SolucaoElite((1, 1, 1, 1), 1)
    avaliadas: dict[Bits, int] = {}

    def avaliar(estado: Bits) -> int:
        custo = 10 + sum((indice + 1) * bit for indice, bit in enumerate(estado))
        avaliadas[estado] = custo
        return custo

    melhor = reconectar(
        a, b, _diferencas, _aplicar, avaliar, 20, 8, random.Random(42)
    )

    assert a.estado not in avaliadas and b.estado not in avaliadas
    assert melhor is not None
    assert melhor.custo == avaliadas[melhor.estado] == min(avaliadas.values())


def test_reconectar__alterna_as_pontas() -> None:
    mais_cara = SolucaoElite((1, 1, 1, 1), 10)
    mais_barata = SolucaoElite((0, 0, 0, 0), 1)
    avaliadas: list[Bits] = []

    def avaliar(estado: Bits) -> int:
        avaliadas.append(estado)
        return 20

    reconectar(
        mais_cara,
        mais_barata,
        _diferencas,
        _aplicar,
        avaliar,
        2,
        8,
        random.Random(42),
    )

    assert len(avaliadas) == 7
    assert all(
        _distancia(estado, mais_barata.estado) == 1 for estado in avaliadas[:4]
    )
    assert all(_distancia(estado, mais_cara.estado) == 1 for estado in avaliadas[4:])


def test_reconectar__vizinhas_nao_tem_intermediaria() -> None:
    a = SolucaoElite((0, 0), 1)
    b = SolucaoElite((0, 1), 2)
    avaliadas: list[Bits] = []

    def avaliar(estado: Bits) -> int:
        avaliadas.append(estado)
        return sum(estado)

    melhor = reconectar(
        a, b, _diferencas, _aplicar, avaliar, 20, 8, random.Random(42)
    )

    assert melhor is None
    assert avaliadas == []


def test_reconectar__pula_inviaveis() -> None:
    a = SolucaoElite((0, 0, 0, 0), 1)
    b = SolucaoElite((1, 1, 1, 1), 2)
    inviaveis: list[Bits] = []

    def avaliar(estado: Bits) -> int | None:
        if sum(estado) == 3:
            return 10
        inviaveis.append(estado)
        return None

    def avaliar_inviavel(estado: Bits) -> None:
        inviaveis.append(estado)

    melhor = reconectar(
        a, b, _diferencas, _aplicar, avaliar, 2, 8, random.Random(42)
    )
    assert len(inviaveis) == 4
    assert melhor is not None
    assert melhor.estado not in inviaveis
    assert sum(melhor.estado) == 3

    melhor = reconectar(
        a, b, _diferencas, _aplicar, avaliar_inviavel, 2, 8, random.Random(42)
    )
    assert melhor is None


def test_reconectar__respeita_maximo_passos_e_amostra() -> None:
    a = SolucaoElite((0,) * 10, 1)
    b = SolucaoElite((1,) * 10, 2)
    avaliadas: list[Bits] = []
    passos, amostra = 3, 2

    def avaliar(estado: Bits) -> int:
        avaliadas.append(estado)
        return sum(estado)

    reconectar(
        a, b, _diferencas, _aplicar, avaliar, passos, amostra, random.Random(42)
    )

    assert len(avaliadas) == passos * amostra


def test_atualizar_elite__regras_do_slide() -> None:
    melhor = SolucaoElite((0, 0, 0, 0, 0), 10)
    pior = SolucaoElite((1, 1, 1, 1, 1), 30)
    intermediaria = SolucaoElite((1, 1, 0, 0, 0), 20)
    elite: list[SolucaoElite[Bits]] = []

    assert atualizar_elite(elite, melhor, _distancia, 3, 2)
    assert not atualizar_elite(
        elite, SolucaoElite(melhor.estado, 5), _distancia, 3, 2
    )
    assert atualizar_elite(elite, pior, _distancia, 3, 2)
    assert atualizar_elite(elite, intermediaria, _distancia, 3, 2)

    parecida = SolucaoElite((1, 1, 0, 0, 1), 15)
    assert not atualizar_elite(elite, parecida, _distancia, 3, 2)

    diversa = SolucaoElite((1, 0, 1, 0, 0), 15)
    assert atualizar_elite(elite, diversa, _distancia, 3, 2)
    assert [outra.estado for outra in elite] == [
        melhor.estado,
        pior.estado,
        diversa.estado,
    ]

    mais_barata = SolucaoElite((0, 0, 0, 0, 1), 5)
    assert atualizar_elite(elite, mais_barata, _distancia, 3, 2)
    assert [outra.estado for outra in elite] == [
        mais_barata.estado,
        pior.estado,
        diversa.estado,
    ]

    elite = [melhor, intermediaria]
    equidistante = SolucaoElite((1, 0, 0, 0, 0), 5)
    assert atualizar_elite(elite, equidistante, _distancia, 2, 2)
    assert [outra.estado for outra in elite] == [melhor.estado, equidistante.estado]


def test_sortear_guia__ignora_distancia_menor_que_dois() -> None:
    a = SolucaoElite((0, 0, 0), 1)
    b = SolucaoElite((0, 1, 0), 2)
    c = SolucaoElite((1, 1, 1), 3)
    gerador = random.Random(42)

    guia = sortear_guia([a, b, c], a.estado, _distancia, gerador)

    assert guia is not None and guia.estado == c.estado
    assert sortear_guia([a, b], a.estado, _distancia, gerador) is None

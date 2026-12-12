from metaheuristics.trabalho.codigos.ga import SEM_FAVORITA
from metaheuristics.trabalho.codigos.ga import Cromossomo
from metaheuristics.trabalho.codigos.ga_pr import aplicar_movimento
from metaheuristics.trabalho.codigos.ga_pr import diferencas_cromossomos
from metaheuristics.trabalho.codigos.ga_pr import distancia_cromossomos
from metaheuristics.trabalho.codigos.ga_pr import executar_ga_pr
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import custo_solucao
from metaheuristics.trabalho.codigos.utils import erros_da_solucao

OTIMO_TOY = 7932


def test_ga_pr__toy_retorna_solucao_viavel(instancia_toy: Instancia) -> None:
    resultado = executar_ga_pr(instancia_toy, semente=42, limite_segundos=0.5)

    assert resultado.melhor_alocacao is not None
    assert resultado.melhores_abertas is not None
    alocacao, abertas = resultado.melhor_alocacao, resultado.melhores_abertas
    assert erros_da_solucao(instancia_toy, alocacao, abertas) == []
    assert custo_solucao(instancia_toy, alocacao, abertas) == resultado.melhor_custo
    assert resultado.melhor_custo_inicial is not None
    assert OTIMO_TOY <= resultado.melhor_custo <= resultado.melhor_custo_inicial


def test_aplicar_movimento__posicao_recebe_o_cliente_do_alvo() -> None:
    corrente = Cromossomo((0, 1, 2, 3), (1, 0, 2, 3))
    alvo = Cromossomo((2, 0, 1, 3), (1, 1, 2, 3))
    movimento = ("posicao", 0)

    assert movimento in diferencas_cromossomos(corrente, alvo)
    resultado = aplicar_movimento(corrente, alvo, movimento)

    assert resultado.ordem[0] == alvo.ordem[0]
    assert sorted(resultado.ordem) == sorted(corrente.ordem)
    assert resultado.favoritas == corrente.favoritas
    assert distancia_cromossomos(resultado, alvo) < distancia_cromossomos(
        corrente, alvo
    )


def test_aplicar_movimento__favorita_copiada_do_alvo() -> None:
    corrente = Cromossomo((0, 1, 2), (0, 1, 2))
    alvo = Cromossomo((2, 1, 0), (1, SEM_FAVORITA, 2))
    movimento = ("favorita", 1)

    assert movimento in diferencas_cromossomos(corrente, alvo)
    resultado = aplicar_movimento(corrente, alvo, movimento)

    assert resultado == Cromossomo(corrente.ordem, (0, alvo.favoritas[1], 2))
    assert (
        distancia_cromossomos(resultado, alvo)
        == distancia_cromossomos(corrente, alvo) - 1
    )


def test_diferencas_cromossomos__iguais_nao_tem_movimento() -> None:
    ponta_a = Cromossomo((0, 1, 2), (0, SEM_FAVORITA, 1))
    ponta_b = Cromossomo((0, 1, 2), (0, SEM_FAVORITA, 1))

    assert diferencas_cromossomos(ponta_a, ponta_b) == []
    assert distancia_cromossomos(ponta_a, ponta_b) == 0

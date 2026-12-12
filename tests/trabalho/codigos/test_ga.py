import random
from functools import partial

from metaheuristics.trabalho.codigos.ga import TAMANHO_POPULACAO
from metaheuristics.trabalho.codigos.ga import Individuo
from metaheuristics.trabalho.codigos.ga import evoluir
from metaheuristics.trabalho.codigos.ga import executar_ga
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import custo_solucao
from metaheuristics.trabalho.codigos.utils import erros_da_solucao
from metaheuristics.trabalho.codigos.utils import executar_rodada

OTIMO_TOY = 7932


def test_ga__toy_retorna_solucao_viavel(instancia_toy: Instancia) -> None:
    resultado = executar_ga(instancia_toy, semente=42, limite_segundos=0.5)

    assert resultado.melhor_alocacao is not None
    assert resultado.melhores_abertas is not None
    alocacao, abertas = resultado.melhor_alocacao, resultado.melhores_abertas
    assert erros_da_solucao(instancia_toy, alocacao, abertas) == []
    assert custo_solucao(instancia_toy, alocacao, abertas) == resultado.melhor_custo
    assert resultado.melhor_custo_inicial is not None
    assert OTIMO_TOY <= resultado.melhor_custo <= resultado.melhor_custo_inicial


def test_evoluir__chama_intensificar_a_cada_geracao(
    instancia_toy: Instancia,
) -> None:
    chamadas = 0

    def falso(
        populacao: list[Individuo], gerador_aleatorio: random.Random
    ) -> list[Individuo]:
        nonlocal chamadas
        assert len(populacao) == TAMANHO_POPULACAO
        chamadas += 1
        return populacao

    executar_rodada(partial(evoluir, intensificar=falso), instancia_toy, 42, 0.3)

    assert chamadas > 0

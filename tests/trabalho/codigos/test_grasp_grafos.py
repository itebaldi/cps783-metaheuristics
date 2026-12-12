from metaheuristics.trabalho.codigos.grasp_grafos import executar_grasp_grafos
from metaheuristics.trabalho.codigos.grasp_grafos import executar_grasp_sa_grafos
from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import custo_solucao
from metaheuristics.trabalho.codigos.utils import erros_da_solucao

OTIMO_TOY = 7932


def test_grasp_grafos__toy_retorna_solucao_viavel(instancia_toy: Instancia) -> None:
    resultado = executar_grasp_grafos(instancia_toy, semente=42, limite_segundos=0.5)

    assert resultado.melhor_alocacao is not None
    assert resultado.melhores_abertas is not None
    alocacao, abertas = resultado.melhor_alocacao, resultado.melhores_abertas
    assert erros_da_solucao(instancia_toy, alocacao, abertas) == []
    assert custo_solucao(instancia_toy, alocacao, abertas) == resultado.melhor_custo
    assert resultado.melhor_custo_inicial is not None
    assert OTIMO_TOY <= resultado.melhor_custo <= resultado.melhor_custo_inicial


def test_grasp_sa_grafos__toy_retorna_solucao_viavel(
    instancia_toy: Instancia,
) -> None:
    resultado = executar_grasp_sa_grafos(
        instancia_toy, semente=42, limite_segundos=0.5
    )

    assert resultado.melhor_alocacao is not None
    assert resultado.melhores_abertas is not None
    alocacao, abertas = resultado.melhor_alocacao, resultado.melhores_abertas
    assert erros_da_solucao(instancia_toy, alocacao, abertas) == []
    assert custo_solucao(instancia_toy, alocacao, abertas) == resultado.melhor_custo
    assert resultado.melhor_custo_inicial is not None
    assert OTIMO_TOY <= resultado.melhor_custo <= resultado.melhor_custo_inicial

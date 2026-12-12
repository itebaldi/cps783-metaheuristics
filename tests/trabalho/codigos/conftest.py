from pathlib import Path

import pytest

from metaheuristics.trabalho.codigos.utils import Instancia
from metaheuristics.trabalho.codigos.utils import ler_instancia

TOY = Path(__file__).parents[1] / "toy.txt"


@pytest.fixture(scope="session")
def instancia_toy() -> Instancia:
    """Instância toy: 4 facilidades, 10 clientes e ótimo 7932."""
    return ler_instancia(TOY)

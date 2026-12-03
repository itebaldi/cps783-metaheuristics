# Parâmetros

**Sementes usadas em todos os métodos:** 42, 101, 202, 303, 404, 505, 606, 707, 808, 909

| Parâmetro | Gulosa | GRASP | GRASP + SA | GRASP + SA (grafos) | GA |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rodadas | 10 | 10 | 10 | 10 | 10 |
| Tempo limite por rodada | max_time_per_mh do config.json | max_time_per_mh do config.json | max_time_per_mh do config.json | max_time_per_mh do config.json | max_time_per_mh do config.json |
| Avaliações viáveis por rodada | sem teto | sem teto | sem teto | sem teto | sem teto |
| Tentativas máximas de construção gulosa | sem teto | X | X | X | X |
| Reinícios máximos | X | sem teto | sem teto | sem teto | X |
| α da lista restrita de candidatos | X | 0,35 | 0,35 | 0,35 | X |
| Passos de busca local por reinício | X | 120 | 120 | 80 | X |
| Tentativas por vizinho da matriz | X | 30 | 30 | X | X |
| Temperatura inicial (SA) | X | X | 100 | 100 | X |
| Temperatura de parada (SA) | X | X | 1e-12 | 1e-12 | X |
| Fator de resfriamento (SA) | X | X | 0,97 | 0,97 | X |
| Tamanho da população (GA) | X | X | X | X | 60 |
| Taxa de mutação (GA) | X | X | X | X | 0,3 |
| Probabilidade de cromossomo aleatório por vaga (GA) | X | X | X | X | 0,1 |
| Tentativas máximas de decodificação (GA) | X | X | X | X | sem teto |

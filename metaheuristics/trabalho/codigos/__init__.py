"""Heuristics and metaheuristics for the CFLP with conflicting customers.

Each method lives in its own module and exposes one function that runs it
with a seed and a time limit:

- ``gulosa.executar_gulosa``: multi-start greedy heuristic;
- ``grasp.executar_grasp``: GRASP on the allocation matrix;
- ``grasp_sa.executar_grasp_sa``: GRASP with simulated annealing;
- ``grasp_grafos.executar_grasp_grafos``: GRASP with graphs and min-cost flow;
- ``grasp_sa_grafos.executar_grasp_sa_grafos``: the same with simulated
  annealing;
- ``grasp_pr_grafos.executar_grasp_pr_grafos``: GRASP with graphs and path relinking;
- ``ga.executar_ga``: genetic algorithm;
- ``ga_pr.executar_ga_pr``: genetic algorithm with path relinking.

The building blocks shared by these methods are in ``utils``.
"""

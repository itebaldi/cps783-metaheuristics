"""Heuristics for the CFLP with conflicting customers, indexed by article section.

Article section and module
--------------------------
3   Definição do Problema — ``utils``
    ``Instancia``, ``ler_instancia``, ``custo_solucao``, ``erros_da_solucao``
5   Heurística Construtiva — ``construtiva``
    ``executar_gulosa``
6.1 GRASP e GRASP com Simulated Annealing — ``grasp``
    ``executar_grasp``, ``executar_grasp_sa``
6.2 GRASP com Grafos, com e sem SA — ``grasp_grafos``
    ``executar_grasp_grafos``, ``executar_grasp_sa_grafos``
7   Metaheurística Populacional — ``ga``
    ``executar_ga``
8.1 Instâncias e Protocolo — ``utils``
    ``executar_rodada``, ``RegistroRodada``
9   Path relinking (future work) — ``path_relinking`` engine shared by
    ``grasp_pr_grafos.executar_grasp_pr_grafos`` and ``ga_pr.executar_ga_pr``
"""

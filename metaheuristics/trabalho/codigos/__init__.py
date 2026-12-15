"""Heuristics for the CFLP with conflicting customers, indexed by article section.

Sections in ``relatorio/artigo_resumido_mh.tex``
-----------------------------------------------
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

Sections in ``Metaheuristica_artigoFINAL.pdf``
---------------------------------------------
7   Path-Relinking — ``path_relinking``
    ``SolucaoElite``, ``atualizar_elite``, ``sortear_guia``, ``reconectar``
7.1 Path-relinking aplicado ao GRASP — ``grasp_pr_grafos``
    ``executar_grasp_pr_grafos``
7.2 Path-relinking aplicado ao Algoritmo Genético — ``ga_pr``
    ``executar_ga_pr``
"""

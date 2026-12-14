# Builder - Project 9

## Run
```bash
python builder.py
python builder.py --changed src/ui.c,src/core.c
python -m unittest -v
```

No external Python packages are needed.

## Buildfile format
```text
target : dependency1 dependency2 | build_time
```

The program reads the Buildfile and creates direct and reverse dependency
graphs using linked nodes. It reports undefined targets, detects cycles,
prints topological orders using Kahn and DFS, groups build layers, finds
the critical path, calculates incremental rebuild targets, and supports
`why` and `rdeps` queries.

Bonus features such as SCC, worker simulation, Gantt charts, and Graphviz
output are not included.

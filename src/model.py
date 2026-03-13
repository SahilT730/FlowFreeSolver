from typing import Dict, Tuple, Set
from ortools.sat.python import cp_model

def solve_flow(
    neighbors: Dict[int, Set[int]],
    endpoints: Dict[str, Tuple[int, int]],
    time_limit_s: float = 10.0,
    workers: int = 8,
):
    """
    Graph-agnostic CP-SAT model:
      - y[n,k]   : node n takes color k
      - e[{u,v},k]: undirected edge used by color k
      - f[u->v,k]: unit flow for connectivity (capacity <= edge used)
    Returns dict with node_color, used_edges, objective, status.
    """
    model = cp_model.CpModel()

    nodes = sorted(neighbors.keys())

    # Undirected edges (dedup)
    edges = []
    seen = set()
    for u in nodes:
        for v in neighbors[u]:
            a, b = (u, v) if u < v else (v, u)
            if (a, b) not in seen:
                seen.add((a, b))
                edges.append((a, b))

    colors = sorted(endpoints.keys())

    # --- Variables ---
    y = {(n, k): model.NewBoolVar(f"y_{n}_{k}") for n in nodes for k in colors}
    e = {((u, v), k): model.NewBoolVar(f"e_{u}_{v}_{k}") for (u, v) in edges for k in colors}

    # Directed arcs for flow
    arcs = []
    for (u, v) in edges:
        arcs.append((u, v))
        arcs.append((v, u))
    f = {((u, v), k): model.NewIntVar(0, 1, f"f_{u}_{v}_{k}") for (u, v) in arcs for k in colors}

    # --- Constraints ---

    # 1) Exactly one color per node
    for n in nodes:
        model.Add(sum(y[(n, k)] for k in colors) == 1)

    # 2) Endpoints fixed to their color
    for k, (s, t) in endpoints.items():
        for kk in colors:
            model.Add(y[(s, kk)] == int(kk == k))
            model.Add(y[(t, kk)] == int(kk == k))

    # 3) Edge capacity + consistency
    for (u, v) in edges:
        # No overlap: an undirected edge can be used by at most one color
        model.Add(sum(e[((u, v), k)] for k in colors) <= 1)
        for k in colors:
            # Edge used only if both endpoints are that color
            model.Add(e[((u, v), k)] <= y[(u, k)])
            model.Add(e[((u, v), k)] <= y[(v, k)])

    # 4) Degree constraints per color
    #    endpoints: degree == 1
    #    internal: degree == 2 iff node has that color
    for k, (s, t) in endpoints.items():
        for n in nodes:
            deg = sum(e[((min(n, m), max(n, m)), k)] for m in neighbors[n])
            if n == s or n == t:
                model.Add(deg == 1)
            else:
                model.Add(deg == 2 * y[(n, k)])

    # 5) Connectivity via unit flow (s -> t)
    #    capacity: flow <= used edge
    for (u, v) in arcs:
        for k in colors:
            a, b = (u, v) if u < v else (v, u)
            model.Add(f[((u, v), k)] <= e[((a, b), k)])

    for k, (s, t) in endpoints.items():
        for n in nodes:
            inflow = sum(f[((u, n), k)] for u in neighbors[n])
            outflow = sum(f[((n, v), k)] for v in neighbors[n])
            if n == s:
                model.Add(outflow - inflow == 1)
            elif n == t:
                model.Add(inflow - outflow == 1)
            else:
                model.Add(inflow == outflow)

    # Small objective to break symmetries
    model.Minimize(sum(e[((u, v), k)] for (u, v) in edges for k in colors))

    # --- Solve ---
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = max(1, int(workers))

    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    node_color = {}
    for n in nodes:
        for k in colors:
            if solver.Value(y[(n, k)]) == 1:
                node_color[n] = k
                break

    used_edges = {k: set() for k in colors}
    for (u, v) in edges:
        for k in colors:
            if solver.Value(e[((u, v), k)]) == 1:
                used_edges[k].add((u, v))  # stored as u<v

    return {
        "status": "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE",
        "node_color": node_color,
        "used_edges": used_edges,
        "objective": solver.ObjectiveValue(),
    }

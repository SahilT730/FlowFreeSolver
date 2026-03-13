from __future__ import annotations
from typing import Dict, Set, Tuple, Optional
from pathlib import Path
import json
import math
import os
import matplotlib.pyplot as plt

# ---- I/O ----

def load_topology(path: str | Path):
    topo = json.loads(Path(path).read_text())
    nodes = set(topo["nodes"])
    neighbors: Dict[int, Set[int]] = {n: set() for n in nodes}
    for u, v in topo["edges"]:
        if u not in nodes or v not in nodes:
            raise ValueError(f"Edge ({u},{v}) references missing node")
        neighbors[u].add(v); neighbors[v].add(u)
    # coords are optional; keys may be strings
    coords = topo.get("coords", None)
    meta = {"name": topo.get("name", None), "coords": coords}
    return nodes, neighbors, meta

def load_level(level_path: str | Path):
    lvl = json.loads(Path(level_path).read_text())
    topo_path = lvl["topology"]
    nodes, neighbors, meta = load_topology(topo_path)
    endpoints = {c: tuple(pair) for c, pair in lvl["endpoints"].items()}

    # sanity checks
    for c, (s, t) in endpoints.items():
        if s not in nodes or t not in nodes:
            raise ValueError(f"Endpoints for {c} not in topology: {(s,t)}")
        if s == t:
            raise ValueError(f"Endpoints for {c} are identical")
    return nodes, neighbors, endpoints, meta

# ---- Drawing ----

PALETTE = {
    "red":    "#e74c3c",
    "green":  "#2ecc71",
    "blue":   "#3498db",
    "yellow": "#f1c40f",
    "orange": "#e67e22",
    "purple": "#9b59b6",
    "pink":   "#ff6ec7",
    "cyan":   "#00d1d1",
    "gray":   "#95a5a6",
    "brown":  "#8e5a3c",
    "white":  "#ecf0f1",
    "black":  "#2c3e50",
}

def _infer_grid_n(nodes: Set[int]) -> Optional[int]:
    if not nodes: return None
    m = max(nodes)
    n2 = m + 1
    n = int(math.isqrt(n2))
    if n * n == n2 and nodes == set(range(n2)):
        return n
    return None

def _positions(nodes: Set[int], coords: Optional[Dict[str, list]]):
    pos: Dict[int, Tuple[float,float]] = {}
    if coords:
        xs, ys = [], []
        for k, (x, y) in coords.items():
            xs.append(x); ys.append(y)
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        sx = (maxx - minx) or 1.0
        sy = (maxy - miny) or 1.0
        for nid in nodes:
            key = str(nid)
            if key not in coords:
                raise ValueError(f"coords missing for node {nid}")
            x, y = coords[key]
            pos[nid] = ((x - minx)/sx, (y - miny)/sy)
        return pos

    N = _infer_grid_n(nodes)
    if N is not None:
        for nid in nodes:
            r, c = divmod(nid, N)
            x = (c + 0.5)/N
            y = 1.0 - (r + 0.5)/N
            pos[nid] = (x, y)
        return pos

    # fallback (generic graph)
    nodes_sorted = sorted(nodes)
    for i, nid in enumerate(nodes_sorted):
        ang = 2*math.pi * i / len(nodes_sorted)
        pos[nid] = (0.5 + 0.4*math.cos(ang), 0.5 + 0.4*math.sin(ang))
    return pos

def draw_solution(
    neighbors: Dict[int, Set[int]],
    node_color: Dict[int, str],
    used_edges: Dict[str, Set[Tuple[int,int]]],
    coords: Optional[Dict[str, list]] = None,
    out_path: Optional[str] = None,
    show: bool = True,
    title: str = "Solution",
):
    nodes = set(neighbors.keys())
    pos = _positions(nodes, coords)

    plt.figure(figsize=(6,6))
    ax = plt.gca()
    ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(title)

    # faint board edges
    for u in nodes:
        for v in neighbors[u]:
            if u < v:
                x1,y1 = pos[u]; x2,y2 = pos[v]
                ax.plot([x1,x2],[y1,y2], linewidth=1.0, alpha=0.15, color="#000000")

    # thick used edges per color
    for color, edges in used_edges.items():
        col = PALETTE.get(color, color)
        for (u,v) in edges:
            x1,y1 = pos[u]; x2,y2 = pos[v]
            ax.plot([x1,x2],[y1,y2], linewidth=6.0, alpha=0.95, solid_capstyle="round", color=col, zorder=2)

    # nodes on top
    for n, c in node_color.items():
        col = PALETTE.get(c, c)
        x, y = pos[n]
        ax.scatter([x],[y], s=220, color=col, edgecolor="#222222", linewidth=1.0, zorder=3)

    if out_path:
        os.makedirs(Path(out_path).parent, exist_ok=True)
        plt.savefig(out_path, bbox_inches="tight", dpi=220)
    if show:
        plt.show()
    plt.close()

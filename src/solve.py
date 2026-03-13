import argparse
from src.io_draw import load_level, draw_solution
from src.model import solve_flow

def main():
    ap = argparse.ArgumentParser(description="Flow-style solver (graph-agnostic CP-SAT)")
    ap.add_argument("--level", required=True, help="Path to level JSON")
    ap.add_argument("--time", type=float, default=10.0, help="Time limit (seconds)")
    ap.add_argument("--no-show", action="store_true", help="Don't pop up a window, only save PNG")
    args = ap.parse_args()

    nodes, neighbors, endpoints, meta = load_level(args.level)
    print(f"Loaded: {len(nodes)} nodes, {sum(len(v) for v in neighbors.values())//2} edges")
    print("Endpoints:", endpoints)

    res = solve_flow(neighbors, endpoints, time_limit_s=args.time)
    if res is None:
        print("No solution found in time.")
        return

    print(f"Status: {res['status']}  objective={res['objective']}")
    node_color = res["node_color"]
    used_edges = res["used_edges"]

    # simple console pretty-print if it's N×N grid (e.g., 5×5)
    n2 = max(nodes) + 1
    N = int(n2**0.5)
    if N*N == n2 and nodes == set(range(n2)):
        for r in range(N):
            row = []
            for c in range(N):
                nid = r*N + c
                row.append(node_color[nid][0].upper())
            print(" ".join(row))
    else:
        print("Node colors:", node_color)

    # draw & save
    coords = meta.get("coords")
    out_path = "images/solution.png"
    draw_solution(
        neighbors=neighbors,
        node_color=node_color,
        used_edges=used_edges,
        coords=coords,
        out_path=out_path,
        show=not args.no_show,
        title="Flow Solution",
    )
    print(f"Saved image -> {out_path}")

if __name__ == "__main__":
    main()

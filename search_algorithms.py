"""
search_algorithms.py
Implementasi modular algoritma pencarian rute pada graf berarah:
- BFS (Breadth-First Search) — Uninformed (jumlah hop minimum)
- UCS (Uniform Cost Search) — Uninformed (waktu tempuh minimum / optimal)
- A*  (A-Star Search)       — Informed (heuristik Haversine -> waktu tempuh admisibel)

Metrik perbandingan yang diukur:
- rute (path)
- total jarak (km)
- total waktu tempuh (menit)
- jumlah node diekspansi (nodes_expanded)
- ukuran frontier maksimum (max_frontier)
- waktu eksekusi (exec_ms)
"""

from collections import deque
import heapq
import time
from typing import Dict, List, Optional, Tuple
from graph_data import haversine_time_heuristic


def _measure_path(graph: Dict[str, List[dict]], path: Optional[List[str]]) -> Tuple[float, float]:
    if not path or len(path) < 2:
        return 0.0, 0.0
    total_time = 0.0
    total_dist = 0.0
    for u, v in zip(path, path[1:]):
        edge = next((nb for nb in graph[u] if nb["to"] == v), None)
        if edge is None:
            return float("inf"), float("inf")
        total_time += edge["time_min"]
        total_dist += edge["dist_km"]
    return round(total_time, 2), round(total_dist, 3)


def bfs(graph: Dict[str, List[dict]], start: str, goal: str) -> dict:
    t0 = time.perf_counter()
    queue = deque([(start, [start])])
    visited = {start}
    expanded: List[str] = []
    max_frontier = 1

    while queue:
        max_frontier = max(max_frontier, len(queue))
        node, path = queue.popleft()
        expanded.append(node)
        if node == goal:
            total_time, total_dist = _measure_path(graph, path)
            return {
                "algoritma": "BFS",
                "ditemukan": True,
                "path": path,
                "hop": len(path) - 1,
                "total_time_min": total_time,
                "total_dist_km": total_dist,
                "nodes_expanded": len(expanded),
                "expanded_order": expanded,
                "max_frontier": max_frontier,
                "exec_ms": round((time.perf_counter() - t0) * 1000, 4),
            }
        for nb in graph[node]:
            nxt = nb["to"]
            if nxt not in visited:
                visited.add(nxt)
                queue.append((nxt, path + [nxt]))

    return {
        "algoritma": "BFS",
        "ditemukan": False,
        "path": [],
        "hop": 0,
        "total_time_min": None,
        "total_dist_km": None,
        "nodes_expanded": len(expanded),
        "expanded_order": expanded,
        "max_frontier": max_frontier,
        "exec_ms": round((time.perf_counter() - t0) * 1000, 4),
    }


def ucs(graph: Dict[str, List[dict]], start: str, goal: str) -> dict:
    t0 = time.perf_counter()
    # Tie-breaker counter agar stabil dan tidak membandingkan list
    counter = 0
    frontier = [(0.0, counter, start, [start])]
    best_cost = {start: 0.0}
    expanded: List[str] = []
    max_frontier = 1

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        cost, _, node, path = heapq.heappop(frontier)
        if cost > best_cost.get(node, float("inf")) + 1e-9:
            continue
        expanded.append(node)
        if node == goal:
            total_time, total_dist = _measure_path(graph, path)
            return {
                "algoritma": "UCS",
                "ditemukan": True,
                "path": path,
                "hop": len(path) - 1,
                "total_time_min": total_time,
                "total_dist_km": total_dist,
                "nodes_expanded": len(expanded),
                "expanded_order": expanded,
                "max_frontier": max_frontier,
                "exec_ms": round((time.perf_counter() - t0) * 1000, 4),
            }
        for nb in graph[node]:
            nxt = nb["to"]
            new_cost = cost + nb["time_min"]
            if new_cost < best_cost.get(nxt, float("inf")) - 1e-9:
                best_cost[nxt] = new_cost
                counter += 1
                heapq.heappush(frontier, (new_cost, counter, nxt, path + [nxt]))

    return {
        "algoritma": "UCS",
        "ditemukan": False,
        "path": [],
        "hop": 0,
        "total_time_min": None,
        "total_dist_km": None,
        "nodes_expanded": len(expanded),
        "expanded_order": expanded,
        "max_frontier": max_frontier,
        "exec_ms": round((time.perf_counter() - t0) * 1000, 4),
    }


def astar(
    graph: Dict[str, List[dict]],
    start: str,
    goal: str,
    mode: str = "jalan_kaki",
    heuristic: Optional[Dict[str, float]] = None,
) -> dict:
    t0 = time.perf_counter()
    h = heuristic if heuristic is not None else haversine_time_heuristic(goal, mode)
    counter = 0
    frontier = [(h[start], 0.0, counter, start, [start])]
    best_g = {start: 0.0}
    expanded: List[str] = []
    max_frontier = 1

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        _, g, _, node, path = heapq.heappop(frontier)
        if g > best_g.get(node, float("inf")) + 1e-9:
            continue
        expanded.append(node)
        if node == goal:
            total_time, total_dist = _measure_path(graph, path)
            return {
                "algoritma": "A*",
                "ditemukan": True,
                "path": path,
                "hop": len(path) - 1,
                "total_time_min": total_time,
                "total_dist_km": total_dist,
                "nodes_expanded": len(expanded),
                "expanded_order": expanded,
                "max_frontier": max_frontier,
                "exec_ms": round((time.perf_counter() - t0) * 1000, 4),
            }
        for nb in graph[node]:
            nxt = nb["to"]
            new_g = g + nb["time_min"]
            if new_g < best_g.get(nxt, float("inf")) - 1e-9:
                best_g[nxt] = new_g
                counter += 1
                new_f = new_g + h[nxt]
                heapq.heappush(frontier, (new_f, new_g, counter, nxt, path + [nxt]))

    return {
        "algoritma": "A*",
        "ditemukan": False,
        "path": [],
        "hop": 0,
        "total_time_min": None,
        "total_dist_km": None,
        "nodes_expanded": len(expanded),
        "expanded_order": expanded,
        "max_frontier": max_frontier,
        "exec_ms": round((time.perf_counter() - t0) * 1000, 4),
    }


def compare_algorithms(
    graph: Dict[str, List[dict]],
    start: str,
    goal: str,
    mode: str = "jalan_kaki",
) -> dict:
    """Menjalankan BFS, UCS, dan A* pada rute yang sama untuk dibandingkan metriknya."""
    h = haversine_time_heuristic(goal, mode)
    res_bfs = bfs(graph, start, goal)
    res_ucs = ucs(graph, start, goal)
    res_astar = astar(graph, start, goal, mode=mode, heuristic=h)
    return {
        "start": start,
        "goal": goal,
        "heuristic_start_min": round(h[start], 2),
        "results": [res_bfs, res_ucs, res_astar],
    }

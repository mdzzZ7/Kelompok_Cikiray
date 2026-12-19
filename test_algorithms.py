"""
test_algorithms.py
Skrip pengujian otomatis untuk memverifikasi:
1. Validitas fisik graf: dist_km >= Haversine(u, v) pada semua ruas
2. Admisibilitas heuristik Haversine (waktu tempuh): h(n) <= h*(n)
3. Konsistensi heuristik: h(u) <= c(u, v) + h(v)
4. Optimalitas A* == UCS pada seluruh pasangan kondisi (cuaca x lalu_lintas x moda x tujuan)
5. Fungsionalitas Forward Chaining (trace & penutupan gang saat hujan deras motor)
"""

from graph_data import NODES, EDGES, build_graph, haversine_time_heuristic
from inference_engine import run_forward_chaining
from search_algorithms import compare_algorithms, ucs, astar


def test_physical_edge_distances():
    for e in EDGES:
        assert e["dist_km"] >= e["straight_km"], (
            f"Ruas {e['u']}->{e['v']} tidak valid: dist_km {e['dist_km']} < straight_km {e['straight_km']}"
        )
    print("[PASS] 1. Validitas fisik jarak ruas >= jarak Haversine.")


def test_admissibility_and_consistency():
    for mode in ("jalan_kaki", "motor"):
        for cuaca in ("cerah", "hujan_ringan", "hujan_deras"):
            for ll in ("lancar", "padat", "macet"):
                res = run_forward_chaining({
                    "anggaran": 35000,
                    "durasi_istirahat": 90,
                    "jam_sekarang": 12,
                    "preferensi_menu": "semua",
                    "mode": mode,
                    "cuaca": cuaca,
                    "lalu_lintas": ll,
                })
                g = build_graph(mode, res["road_multipliers"], res["closed_classes"])
                for goal in NODES:
                    h = haversine_time_heuristic(goal, mode)
                    # Cek konsistensi tiap edge berarah
                    for u, nbs in g.items():
                        for nb in nbs:
                            v, c = nb["to"], nb["time_min"]
                            assert h[u] <= c + h[v] + 1e-3, (
                                f"Tidak konsisten ({mode},{cuaca},{ll}): h({u})={h[u]} > {c} + h({v})={h[v]}"
                            )
                    # Cek admisibilitas terhadap biaya UCS optimal & kesamaan A* == UCS
                    for start in NODES:
                        if start == goal:
                            continue
                        r_ucs = ucs(g, start, goal)
                        r_astar = astar(g, start, goal, mode=mode, heuristic=h)
                        assert r_ucs["ditemukan"] == r_astar["ditemukan"], (
                            f"Status ditemukan berbeda untuk {start}->{goal}"
                        )
                        if r_ucs["ditemukan"]:
                            assert h[start] <= r_ucs["total_time_min"] + 1e-2, (
                                f"Tidak admisibel: h({start})={h[start]} > UCS={r_ucs['total_time_min']}"
                            )
                            assert abs(r_ucs["total_time_min"] - r_astar["total_time_min"]) <= 1e-2, (
                                f"A* tidak optimal! UCS={r_ucs['total_time_min']} vs A*={r_astar['total_time_min']}"
                            )
    print("[PASS] 2. Admisibilitas, konsistensi heuristik Haversine, dan optimalitas A* == UCS pada 18 skenario x semua pasangan node.")


def test_forward_chaining_rules():
    res = run_forward_chaining({
        "anggaran": 15000,
        "durasi_istirahat": 30,
        "jam_sekarang": 12,
        "preferensi_menu": "semua",
        "mode": "motor",
        "cuaca": "hujan_deras",
        "lalu_lintas": "macet",
        "wajib_pedas": False,
        "wajib_berkuah": False,
        "vegetarian": False,
    })
    assert "butuh_area_teduh" in res["derived_facts"]
    assert "hujan_ekstrem" in res["derived_facts"]
    assert "hindari_arteri" in res["derived_facts"]
    assert "mode_kilat" in res["derived_facts"]
    assert "gang" in res["closed_classes"], "Ruas gang harus tertutup untuk motor saat hujan deras!"
    assert all(p["area_teduh"] for p in res["eligible_places"]), "Semua tempat layak saat hujan wajib beratap/teduh!"
    print(f"[PASS] 3. Forward Chaining multi-hop aktif ({len(res['trace'])} aturan terpicu, {len(res['eligible_places'])} kandidat lolos, {len(res['rejected_places'])} ditolak).")


def print_sample_benchmark():
    print("\n--- Contoh Perbandingan Algoritma (UMMI -> N_RE_MARTADINATA, Motor, Cerah, Macet) ---")
    fc = run_forward_chaining({
        "anggaran": 25000,
        "durasi_istirahat": 60,
        "jam_sekarang": 17,
        "preferensi_menu": "semua",
        "mode": "motor",
        "cuaca": "cerah",
        "lalu_lintas": "macet",
    })
    g = build_graph("motor", fc["road_multipliers"], fc["closed_classes"])
    cmp_res = compare_algorithms(g, "UMMI", "N_RE_MARTADINATA", mode="motor")
    print(f"Heuristik Haversine h(UMMI) = {cmp_res['heuristic_start_min']} mnt")
    print(f"{'Algoritma':<8} | {'Hop':>3} | {'Jarak(km)':>9} | {'Waktu(mnt)':>10} | {'Expanded':>8} | {'MaxFrontier':>11} | Rute")
    print("-" * 105)
    for r in cmp_res["results"]:
        print(
            f"{r['algoritma']:<8} | {r['hop']:>3} | {r['total_dist_km']:>9.3f} | "
            f"{r['total_time_min']:>10.2f} | {r['nodes_expanded']:>8} | {r['max_frontier']:>11} | {' -> '.join(r['path'])}"
        )


if __name__ == "__main__":
    test_physical_edge_distances()
    test_admissibility_and_consistency()
    test_forward_chaining_rules()
    print_sample_benchmark()

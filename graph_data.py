"""
graph_data.py
Pemodelan jaringan jalan berarah di sekitar Kampus UMMI (Cikole, Kota Sukabumi).
CATATAN: Koordinat, panjang ruas, dan faktor lalu lintas bersifat SIMULASI/ILUSTRASI
dan dapat diganti langsung dengan data survei lapangan.
"""

import math
from typing import Dict, List, Tuple, Optional

# Format node: node_id -> (nama_label, lat, lon, zona)
NODES: Dict[str, Tuple[str, float, float, str]] = {
    "UMMI": ("Kampus UMMI (Titik Awal)", -6.91780, 106.93550, "Cikole"),
    "N_GERBANG_BELAKANG": ("Gerbang Belakang UMMI", -6.91660, 106.93440, "Cikole"),
    "N_GANG_KAMPUS": ("Simpang Gang Kampus", -6.91890, 106.93420, "Cikole"),
    "N_SYAM_UTARA": ("Jl. R. Syamsudin Utara", -6.91540, 106.93590, "Cikole"),
    "N_SILIWANGI_T": ("Simpang Siliwangi Timur", -6.91820, 106.93210, "Cikole"),
    "N_SILIWANGI_B": ("Simpang Siliwangi Barat", -6.91950, 106.92960, "Cikole"),
    "N_CIAUL_TIMUR": ("Kawasan Ciaul Timur", -6.91460, 106.93830, "Ciaul"),
    "N_SUKAKARYA": ("Simpang Sukakarya", -6.91620, 106.93890, "Ciaul"),
    "N_CIK_TENGAH": ("Pusat Cikole", -6.92080, 106.93290, "Cikole"),
    "N_RE_MARTADINATA": ("Koridor RE Martadinata", -6.92190, 106.93010, "Cikole"),
    "N_AHMAD_YANI": ("Koridor Ahmad Yani", -6.92310, 106.92770, "Cikole"),
    "N_GUNUNGPUYUH": ("Simpang Gunungpuyuh", -6.91480, 106.92930, "Gunungpuyuh"),
    "N_DEWISARTIKA": ("Koridor Dewi Sartika", -6.92250, 106.93460, "Cikole"),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Menghitung jarak garis lurus (Haversine) dalam satuan kilometer."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# Daftar ruas jalan berarah:
# (u, v, faktor_liku, kelas, bidirectional, walk_allowed, motor_allowed, nama_ruas)
# Panjang ruas aktual (km) dihitung = max(faktor_liku * haversine, haversine * 1.02)
# agar dijamin secara fisik jarak jalan >= jarak garis lurus (admisibel!).
RAW_EDGES = [
    ("UMMI", "N_GERBANG_BELAKANG", 1.15, "gang", True, True, False, "Jalur Pedestrian Belakang"),
    ("UMMI", "N_SYAM_UTARA", 1.18, "kolektor", True, True, True, "Jl. R. Syamsudin S.H."),
    ("UMMI", "N_GANG_KAMPUS", 1.12, "gang", True, True, True, "Gang Kampus"),
    ("UMMI", "N_DEWISARTIKA", 1.28, "arteri", True, True, True, "Jl. Utama Dewi Sartika"),
    ("N_GERBANG_BELAKANG", "N_SYAM_UTARA", 1.20, "gang", True, True, False, "Jalan Setapak Utara"),
    ("N_GERBANG_BELAKANG", "N_SILIWANGI_T", 1.22, "lokal", True, True, True, "Gang Mawar"),
    ("N_SYAM_UTARA", "N_CIAUL_TIMUR", 1.20, "kolektor", True, True, True, "Akses Ciaul Timur"),
    ("N_SYAM_UTARA", "N_GUNUNGPUYUH", 1.24, "kolektor", True, True, True, "Jl. Gunungpuyuh"),
    ("N_CIAUL_TIMUR", "N_SUKAKARYA", 1.16, "lokal", True, True, True, "Jl. Ciaul-Sukakarya"),
    ("N_SUKAKARYA", "UMMI", 1.25, "lokal", True, True, True, "Akses Timur UMMI"),
    ("N_GANG_KAMPUS", "N_SILIWANGI_T", 1.18, "lokal", True, True, True, "Gang Siliwangi"),
    ("N_GANG_KAMPUS", "N_CIK_TENGAH", 1.20, "lokal", True, True, True, "Akses Cikole Tengah"),
    ("N_SILIWANGI_T", "N_SILIWANGI_B", 1.15, "kolektor", True, True, True, "Jl. Siliwangi"),
    ("N_SILIWANGI_T", "N_GUNUNGPUYUH", 1.26, "lokal", True, True, True, "Jl. Penghubung Utara"),
    ("N_SILIWANGI_B", "N_GUNUNGPUYUH", 1.22, "lokal", True, True, True, "Jl. Veteran Barat"),
    # Contoh ruas satu arah untuk kendaraan bermotor (pejalan kaki tetap bisa dua arah)
    ("N_SILIWANGI_B", "N_RE_MARTADINATA", 1.18, "arteri", False, True, True, "Jl. RE Martadinata (1 Arah)"),
    ("N_RE_MARTADINATA", "N_AHMAD_YANI", 1.16, "arteri", False, True, True, "Jl. Ahmad Yani (1 Arah)"),
    ("N_AHMAD_YANI", "N_CIK_TENGAH", 1.22, "kolektor", True, True, True, "Jl. Pasar Pelita Timur"),
    ("N_RE_MARTADINATA", "N_CIK_TENGAH", 1.18, "kolektor", True, True, True, "Jl. Stasiun-Cikole"),
    ("N_CIK_TENGAH", "N_DEWISARTIKA", 1.18, "arteri", True, True, True, "Jl. Dewi Sartika"),
    ("N_DEWISARTIKA", "N_SUKAKARYA", 1.25, "lokal", True, True, True, "Akses Selatan Ciaul"),
    ("N_SILIWANGI_B", "N_CIK_TENGAH", 1.24, "lokal", True, True, True, "Gang Tengah"),
    ("N_CIAUL_TIMUR", "N_DEWISARTIKA", 1.32, "lokal", True, True, True, "Jalan Lingkar Timur"),
]

# Kecepatan dasar (km/jam) sebelum faktor lalu lintas/cuaca.
# Nilai maksimum absolut dipakai sebagai pembagi heuristik Haversine agar ADMISIBEL!
BASE_SPEED_KMH = {
    "jalan_kaki": {"arteri": 4.8, "kolektor": 4.8, "lokal": 4.5, "gang": 4.5},
    "motor": {"arteri": 36.0, "kolektor": 30.0, "lokal": 22.0, "gang": 15.0},
}

MAX_POSSIBLE_SPEED_KMH = {
    "jalan_kaki": 4.8,
    "motor": 36.0,
}


def _generate_edges() -> List[dict]:
    edges = []
    for u, v, faktor_liku, kelas, bidir, walk_ok, motor_ok, nama in RAW_EDGES:
        lat1, lon1 = NODES[u][1], NODES[u][2]
        lat2, lon2 = NODES[v][1], NODES[v][2]
        straight_km = haversine_km(lat1, lon1, lat2, lon2)
        dist_km = round(max(straight_km * faktor_liku, straight_km * 1.02), 4)
        edges.append({
            "u": u,
            "v": v,
            "dist_km": dist_km,
            "straight_km": round(straight_km, 4),
            "kelas": kelas,
            "bidirectional": bidir,
            "walk_allowed": walk_ok,
            "motor_allowed": motor_ok,
            "nama_ruas": nama,
        })
    return edges


EDGES = _generate_edges()


def build_graph(
    mode: str = "jalan_kaki",
    road_multipliers: Optional[Dict[str, float]] = None,
    closed_classes: Optional[List[str]] = None,
    closed_edges: Optional[List[Tuple[str, str]]] = None,
) -> Dict[str, List[dict]]:
    """
    Membangun adjacency list graf berarah dengan bobot:
    - cost_min: waktu tempuh (menit), dipengaruhi hasil Forward Chaining (cuaca & lalu lintas)
    - dist_km: jarak tempuh fisik (km)
    """
    road_multipliers = road_multipliers or {}
    closed_classes_set = set(closed_classes or [])
    closed_edge_set = {frozenset(e) for e in (closed_edges or [])}

    graph: Dict[str, List[dict]] = {n: [] for n in NODES}
    speed_table = BASE_SPEED_KMH.get(mode, BASE_SPEED_KMH["jalan_kaki"])

    for e in EDGES:
        if e["kelas"] in closed_classes_set or frozenset((e["u"], e["v"])) in closed_edge_set:
            continue
        if mode == "jalan_kaki" and not e["walk_allowed"]:
            continue
        if mode == "motor" and not e["motor_allowed"]:
            continue

        base_speed = speed_table[e["kelas"]]
        # Multiplier >= 1.0 berarti waktu tempuh lebih lambat -> kecepatan efektif <= base_speed <= MAX_POSSIBLE_SPEED_KMH
        mult = max(1.0, float(road_multipliers.get(e["kelas"], 1.0)))
        effective_speed = base_speed / mult
        time_min = (e["dist_km"] / effective_speed) * 60.0

        info_uv = {
            "to": e["v"],
            "time_min": round(time_min, 4),
            "dist_km": e["dist_km"],
            "kelas": e["kelas"],
            "nama_ruas": e["nama_ruas"],
            "bidirectional": e["bidirectional"],
        }
        graph[e["u"]].append(info_uv)

        # Untuk pejalan kaki, ruas 1 arah kendaraan tetap bisa dilalui dua arah
        can_reverse = e["bidirectional"] or (mode == "jalan_kaki")
        if can_reverse:
            info_vu = dict(info_uv)
            info_vu["to"] = e["u"]
            graph[e["v"]].append(info_vu)

    for n in graph:
        graph[n].sort(key=lambda item: item["to"])
    return graph


def haversine_time_heuristic(goal_node: str, mode: str = "jalan_kaki") -> Dict[str, float]:
    """
    Heuristik admisibel & konsisten dalam satuan MENIT:
    h(n) = jarak_garis_lurus_Haversine(n, goal) / kecepatan_maksimum_mode * 60
    """
    vmax = MAX_POSSIBLE_SPEED_KMH.get(mode, MAX_POSSIBLE_SPEED_KMH["jalan_kaki"])
    glat, glon = NODES[goal_node][1], NODES[goal_node][2]
    h = {}
    for n, (_, lat, lon, _) in NODES.items():
        d_km = haversine_km(lat, lon, glat, glon)
        h[n] = round((d_km / vmax) * 60.0, 4)
    return h


def export_map_payload(graph: Dict[str, List[dict]]) -> dict:
    """Mengembalikan data node dan edge untuk visualisasi SVG di frontend."""
    nodes_out = [
        {"id": nid, "nama": info[0], "lat": info[1], "lon": info[2], "zona": info[3]}
        for nid, info in NODES.items()
    ]
    edges_out = []
    seen = set()
    for u, neighbors in graph.items():
        for nb in neighbors:
            v = nb["to"]
            pair_key = (u, v) if not nb["bidirectional"] else tuple(sorted((u, v)))
            if pair_key in seen:
                continue
            seen.add(pair_key)
            edges_out.append({
                "from": u,
                "to": v,
                "dist_km": nb["dist_km"],
                "time_min": nb["time_min"],
                "kelas": nb["kelas"],
                "nama_ruas": nb["nama_ruas"],
                "bidirectional": nb["bidirectional"],
            })
    return {"nodes": nodes_out, "edges": edges_out}

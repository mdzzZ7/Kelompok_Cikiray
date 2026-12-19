"""
app.py
Antarmuka web Flask modular untuk Sistem Rekomendasi & Optimasi Rute Tempat Makan Hemat UMMI
(Integrasi Forward Chaining + BFS, UCS, dan A* Heuristik Haversine).
"""

from flask import Flask, jsonify, render_template, request
from graph_data import build_graph, export_map_payload, NODES
from inference_engine import run_forward_chaining
from search_algorithms import compare_algorithms

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    payload = request.get_json(silent=True) or {}

    try:
        anggaran = int(payload.get("anggaran", 18000))
        durasi_istirahat = int(payload.get("durasi_istirahat", 45))
        jam_sekarang = int(payload.get("jam_sekarang", 12))
    except (ValueError, TypeError):
        return jsonify({"error": "Anggaran, durasi istirahat, dan jam harus berupa angka."}), 400

    user_facts = {
        "anggaran": max(5000, anggaran),
        "durasi_istirahat": max(10, durasi_istirahat),
        "jam_sekarang": min(23, max(0, jam_sekarang)),
        "preferensi_menu": str(payload.get("preferensi_menu", "semua")),
        "mode": "motor" if payload.get("mode") == "motor" else "jalan_kaki",
        "cuaca": str(payload.get("cuaca", "cerah")),
        "lalu_lintas": str(payload.get("lalu_lintas", "lancar")),
        "wajib_pedas": bool(payload.get("wajib_pedas", False)),
        "wajib_berkuah": bool(payload.get("wajib_berkuah", False)),
        "vegetarian": bool(payload.get("vegetarian", False)),
    }

    # 1. Tahap Reasoning: Forward Chaining
    reasoning = run_forward_chaining(user_facts)
    origin = reasoning["campus_origin"]

    # 2. Bangun graf berarah menggunakan bobot & penutupan ruas hasil Forward Chaining
    graph = build_graph(
        mode=user_facts["mode"],
        road_multipliers=reasoning["road_multipliers"],
        closed_classes=reasoning["closed_classes"],
    )

    # 3. Tahap Searching: bandingkan BFS, UCS, dan A* untuk setiap kandidat layak
    recommendations = []
    excluded_by_time = []

    for place in reasoning["eligible_places"]:
        goal = place["node_id"]
        cmp_res = compare_algorithms(graph, origin, goal, mode=user_facts["mode"])
        astar_res = cmp_res["results"][2]
        if not astar_res["ditemukan"]:
            place["rejected_reasons"].append("Rute tidak terjangkau pada kondisi jalan saat ini.")
            excluded_by_time.append(place)
            continue

        # Estimasi total pulang-pergi + makan
        travel_rt = round(astar_res["total_time_min"] * 2, 2)
        total_cycle = round(travel_rt + place["estimasi_makan_menit"], 2)
        muat_jadwal = total_cycle <= user_facts["durasi_istirahat"]

        rec_entry = {
            **place,
            "node_label": NODES[goal][0],
            "travel_one_way_min": astar_res["total_time_min"],
            "travel_round_trip_min": travel_rt,
            "total_cycle_min": total_cycle,
            "muat_jadwal": muat_jadwal,
            "comparison": cmp_res,
        }
        if muat_jadwal:
            recommendations.append(rec_entry)
        else:
            rec_entry["rejected_reasons"].append(
                f"Total waktu PP + makan ({total_cycle:.1f} mnt) > durasi istirahat ({user_facts['durasi_istirahat']} mnt)."
            )
            excluded_by_time.append(rec_entry)

    # Urutkan rekomendasi: skor aturan tertinggi, lalu total waktu tercepat
    recommendations.sort(key=lambda r: (-r["skor_aturan"], r["total_cycle_min"], r["harga_min"]))

    return jsonify({
        "dataset_note": reasoning["dataset_note"],
        "tanggal_survei": reasoning["tanggal_survei"],
        "origin": origin,
        "user_facts": user_facts,
        "derived_facts": reasoning["derived_facts"],
        "road_multipliers": reasoning["road_multipliers"],
        "closed_classes": reasoning["closed_classes"],
        "trace": reasoning["trace"],
        "recommendations": recommendations,
        "rejected": reasoning["rejected_places"] + excluded_by_time,
        "map_data": export_map_payload(graph),
    })


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)

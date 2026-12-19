"""
inference_engine.py
Mesin inferensi Forward Chaining (data-driven reasoning) dengan pencatatan trace lengkap.
Menghasilkan:
1. Pengali bobot ruas jalan (multipliers) dan kelas jalan tertutup untuk modul Searching
2. Fakta turunan (derived_facts) dari rantai aturan multi-hop
3. Daftar kandidat tempat makan yang lolos penyaringan awal beserta penjelasan aturan
"""

from typing import Dict, List
from knowledge_base import (
    load_places_dataset,
    get_road_rules,
    get_derived_road_rules,
    evaluate_place_rules,
)


def run_forward_chaining(user_facts: dict) -> dict:
    """
    Menjalankan Forward Chaining dalam 3 tahap berurutan:
    - Tahap 1: Penalaran kondisi jalan & cuaca (RJ-01 s.d. RJ-05)
    - Tahap 2: Multi-hop chaining dari fakta turunan (RJ-06 s.d. RJ-07)
    - Tahap 3: Penyaringan kandidat tempat makan (RK-01 s.d. RK-07)
    """
    state = {
        "facts": set(),
        "multipliers": {"arteri": 1.0, "kolektor": 1.0, "lokal": 1.0, "gang": 1.0},
        "closed_classes": [],
    }
    trace: List[dict] = []

    # Tahap 1: Aturan awal kondisi jalan
    for rule in get_road_rules():
        if rule["id"] == "RJ-06":
            continue
        if rule["kondisi"](user_facts):
            note = rule["aksi"](user_facts, state)
            trace.append({
                "tahap": "Kondisi Jalan (Hop 1)",
                "rule_id": rule["id"],
                "nama": rule["nama"],
                "keterangan": note,
            })

    # Tahap 2: Aturan turunan (multi-hop)
    for rule in get_derived_road_rules():
        if rule["kondisi"](user_facts, state):
            note = rule["aksi"](user_facts, state)
            trace.append({
                "tahap": "Penalaran Turunan (Hop 2)",
                "rule_id": rule["id"],
                "nama": rule["nama"],
                "keterangan": note,
            })

    # Tahap 3: Penyaringan tempat makan
    dataset = load_places_dataset()
    eligible_places = []
    rejected_places = []

    for place in dataset["places"]:
        result = evaluate_place_rules(place, user_facts, state["facts"])
        entry = {**place, **result}
        if result["layak"]:
            eligible_places.append(entry)
        else:
            rejected_places.append(entry)

    eligible_places.sort(key=lambda x: (-x["skor_aturan"], x["harga_min"]))

    return {
        "dataset_note": dataset.get("_catatan", ""),
        "tanggal_survei": dataset.get("tanggal_survei", ""),
        "campus_origin": dataset.get("campus_origin", "UMMI"),
        "initial_facts": user_facts,
        "derived_facts": sorted(state["facts"]),
        "road_multipliers": state["multipliers"],
        "closed_classes": state["closed_classes"],
        "trace": trace,
        "eligible_places": eligible_places,
        "rejected_places": rejected_places,
    }

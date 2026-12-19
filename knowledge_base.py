"""
knowledge_base.py
Basis pengetahuan (Knowledge Base) untuk sistem rekomendasi tempat makan hemat UMMI:
- Memuat kandidat tempat makan dari data/places.json
- Mendefinisikan aturan produksi IF-THEN untuk mesin Forward Chaining
"""

import json
import os
from typing import Dict, List

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "places.json")


def load_places_dataset() -> dict:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_road_rules() -> List[dict]:
    """
    Aturan IF-THEN untuk menentukan pengali bobot waktu tempuh ruas jalan
    berdasarkan kondisi cuaca, lalu lintas, dan moda transportasi.
    Semua pengali >= 1.0 agar admisibilitas heuristik Haversine tetap terjaga.
    """
    return [
        {
            "id": "RJ-01",
            "nama": "Cuaca Hujan Ringan",
            "deskripsi": "IF cuaca == hujan_ringan THEN waktu tempuh semua ruas bertambah (jalan_kaki +20%, motor +15%).",
            "kondisi": lambda f: f["cuaca"] == "hujan_ringan",
            "aksi": lambda f, s: (
                s["multipliers"].update({
                    "arteri": max(s["multipliers"]["arteri"], 1.15 if f["mode"] == "motor" else 1.20),
                    "kolektor": max(s["multipliers"]["kolektor"], 1.18 if f["mode"] == "motor" else 1.20),
                    "lokal": max(s["multipliers"]["lokal"], 1.22 if f["mode"] == "motor" else 1.25),
                    "gang": max(s["multipliers"]["gang"], 1.25),
                }),
                s["facts"].add("butuh_area_teduh"),
                "Penalti hujan ringan diterapkan + fakta 'butuh_area_teduh' ditambahkan.",
            )[2],
        },
        {
            "id": "RJ-02",
            "nama": "Cuaca Hujan Deras",
            "deskripsi": "IF cuaca == hujan_deras THEN jalan lokal/gang melambat tajam, tempat wajib beratap/teduh.",
            "kondisi": lambda f: f["cuaca"] == "hujan_deras",
            "aksi": lambda f, s: (
                s["multipliers"].update({
                    "arteri": max(s["multipliers"]["arteri"], 1.35 if f["mode"] == "motor" else 1.45),
                    "kolektor": max(s["multipliers"]["kolektor"], 1.45 if f["mode"] == "motor" else 1.50),
                    "lokal": max(s["multipliers"]["lokal"], 1.65),
                    "gang": max(s["multipliers"]["gang"], 1.85),
                }),
                s["facts"].add("butuh_area_teduh"),
                s["facts"].add("hujan_ekstrem"),
                "Penalti hujan deras diterapkan (gang x1.85) + fakta 'butuh_area_teduh' & 'hujan_ekstrem'.",
            )[3],
        },
        {
            "id": "RJ-03",
            "nama": "Lalu Lintas Padat",
            "deskripsi": "IF lalu_lintas == padat AND mode == motor THEN ruas arteri/kolektor melambat.",
            "kondisi": lambda f: f["lalu_lintas"] == "padat" and f["mode"] == "motor",
            "aksi": lambda f, s: (
                s["multipliers"].update({
                    "arteri": round(s["multipliers"]["arteri"] * 1.35, 3),
                    "kolektor": round(s["multipliers"]["kolektor"] * 1.25, 3),
                    "lokal": round(s["multipliers"]["lokal"] * 1.10, 3),
                }),
                "Pengali macet padat diterapkan pada motor (arteri x1.35, kolektor x1.25, lokal x1.10).",
            )[1],
        },
        {
            "id": "RJ-04",
            "nama": "Lalu Lintas Macet Parah",
            "deskripsi": "IF lalu_lintas == macet AND mode == motor THEN ruas arteri sangat lambat (x2.0), kolektor (x1.6).",
            "kondisi": lambda f: f["lalu_lintas"] == "macet" and f["mode"] == "motor",
            "aksi": lambda f, s: (
                s["multipliers"].update({
                    "arteri": round(s["multipliers"]["arteri"] * 2.0, 3),
                    "kolektor": round(s["multipliers"]["kolektor"] * 1.6, 3),
                    "lokal": round(s["multipliers"]["lokal"] * 1.2, 3),
                }),
                s["facts"].add("hindari_arteri"),
                "Pengali macet parah diterapkan (arteri x2.0, kolektor x1.6) + fakta 'hindari_arteri'.",
            )[2],
        },
        {
            "id": "RJ-05",
            "nama": "Pejalan Kaki Kebal Macet",
            "deskripsi": "IF mode == jalan_kaki AND lalu_lintas IN (padat, macet) THEN jalur arteri tetap lancar bagi pejalan kaki.",
            "kondisi": lambda f: f["mode"] == "jalan_kaki" and f["lalu_lintas"] in ("padat", "macet"),
            "aksi": lambda f, s: "Pejalan kaki tidak terdampak kemacetan kendaraan (bobot lalu lintas x1.0).",
        },
        {
            "id": "RJ-06",
            "nama": "Gang Tertutup Saat Hujan Deras (Motor)",
            "deskripsi": "IF hujan_ekstrem AND mode == motor THEN ruas gang ditutup sementara karena rawan genangan/licin.",
            "kondisi": lambda f, s=None: False,  # dievaluasi dinamis pada tahap chaining kedua
            "aksi": lambda f, s: "",
        },
    ]


def get_derived_road_rules() -> List[dict]:
    """Aturan tingkat kedua (multi-hop forward chaining) yang memicu fakta dari aturan sebelumnya."""
    return [
        {
            "id": "RJ-06",
            "nama": "Penutupan Gang Saat Hujan Ekstrem",
            "deskripsi": "IF fakta 'hujan_ekstrem' AND mode == motor THEN tutup kelas ruas 'gang'.",
            "kondisi": lambda f, s: ("hujan_ekstrem" in s["facts"]) and f["mode"] == "motor",
            "aksi": lambda f, s: (
                s["closed_classes"].append("gang"),
                "Ruas kelas 'gang' ditutup otomatis untuk motor demi keselamatan.",
            )[1],
        },
        {
            "id": "RJ-07",
            "nama": "Batas Waktu Istirahat Ketat",
            "deskripsi": "IF durasi_istirahat <= 30 menit THEN fakta 'mode_kilat' aktif (prioritaskan tempat dekat & saji cepat).",
            "kondisi": lambda f, s: f["durasi_istirahat"] <= 30,
            "aksi": lambda f, s: (
                s["facts"].add("mode_kilat"),
                "Fakta 'mode_kilat' aktif: sistem ketat menyaring waktu makan + pulang-pergi.",
            )[1],
        },
    ]


def evaluate_place_rules(place: dict, user_facts: dict, derived_facts: set) -> Dict[str, object]:
    """
    Mengevaluasi satu kandidat tempat makan menggunakan aturan IF-THEN (RK-01 s.d. RK-07).
    Mengembalikan status layak/tidak beserta daftar aturan yang lolos & gagal.
    """
    triggered = []
    rejected_reasons = []
    bonus_notes = []
    score = 0

    budget = user_facts["anggaran"]
    jam = user_facts["jam_sekarang"]
    preferensi = user_facts.get("preferensi_menu", "semua")
    wajib_pedas = user_facts.get("wajib_pedas", False)
    wajib_berkuah = user_facts.get("wajib_berkuah", False)
    vegetarian = user_facts.get("vegetarian", False)
    durasi = user_facts["durasi_istirahat"]

    # RK-01: Anggaran minimum terjangkau
    if place["harga_min"] <= budget:
        triggered.append("RK-01 (Anggaran Terjangkau)")
        if place["harga_max"] <= budget:
            score += 20
            bonus_notes.append("Seluruh menu masuk anggaran")
        else:
            score += 10
    else:
        rejected_reasons.append(f"RK-01 gagal: harga min Rp{place['harga_min']:,} > anggaran Rp{budget:,}")

    # RK-02: Jam operasional
    if place["jam_buka"] <= jam < place["jam_tutup"]:
        triggered.append("RK-02 (Sedang Buka)")
        score += 15
    else:
        rejected_reasons.append(
            f"RK-02 gagal: tutup pada jam {jam:02d}:00 (buka {place['jam_buka']:02d}:00–{place['jam_tutup']:02d}:00)"
        )

    # RK-03: Preferensi kategori menu
    if preferensi == "semua" or place["kategori"] == preferensi:
        triggered.append("RK-03 (Kategori Menu Sesuai)")
        score += 15
    else:
        rejected_reasons.append(f"RK-03 gagal: kategori '{place['kategori']}' != '{preferensi}'")

    # RK-04: Filter khusus pedas / berkuah / vegetarian
    if wajib_pedas and not place["ada_pedas"]:
        rejected_reasons.append("RK-04 gagal: tidak tersedia menu pedas")
    if wajib_berkuah and not place["ada_berkuah"]:
        rejected_reasons.append("RK-04 gagal: tidak tersedia menu berkuah")
    if vegetarian and not place["ramah_vegetarian"]:
        rejected_reasons.append("RK-04 gagal: bukan pilihan ramah vegetarian")
    if not any(r.startswith("RK-04") for r in rejected_reasons):
        triggered.append("RK-04 (Preferensi Diet/Rasa Terpenuhi)")

    # RK-05: Syarat tempat teduh saat hujan (fakta turunan dari RJ-01 / RJ-02)
    if "butuh_area_teduh" in derived_facts:
        if place["area_teduh"]:
            triggered.append("RK-05 (Area Beratap/Teduh Saat Hujan)")
            score += 15
        else:
            rejected_reasons.append("RK-05 gagal: tidak memiliki area teduh saat hujan")
    else:
        score += 5

    # RK-06: Waktu makan dasar vs durasi istirahat (sebelum ditambah waktu tempuh PP)
    if place["estimasi_makan_menit"] < durasi:
        triggered.append("RK-06 (Waktu Makan Dasar Cukup)")
    else:
        rejected_reasons.append(
            f"RK-06 gagal: estimasi makan {place['estimasi_makan_menit']} mnt >= istirahat {durasi} mnt"
        )

    # RK-07: Prioritas mode kilat
    if "mode_kilat" in derived_facts and place["estimasi_makan_menit"] <= 15:
        triggered.append("RK-07 (Prioritas Saji Cepat)")
        score += 15
        bonus_notes.append("Saji cepat (<= 15 mnt)")

    # Bonus efisiensi harga & keramaian
    hemat_ratio = max(0.0, (budget - place["harga_min"]) / max(1, budget))
    score += round(hemat_ratio * 20, 1)
    if place["area_ramai"] == "sepi":
        score += 5

    return {
        "layak": len(rejected_reasons) == 0,
        "skor_aturan": round(score, 1),
        "triggered": triggered,
        "rejected_reasons": rejected_reasons,
        "bonus_notes": bonus_notes,
    }

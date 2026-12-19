# MakanHemat UMMI — Aplikasi Kecerdasan Buatan (Python + Flask)

Aplikasi web modular berbasis **Python (Flask)** yang mengintegrasikan **Forward Chaining** (penalaran berbasis aturan) dengan **Uninformed Search (BFS, UCS)** dan **Informed Search (A* dengan heuristik Haversine yang dikonversi ke waktu tempuh)** untuk merekomendasikan tempat makan hemat dan rute teroptimal di sekitar Kampus UMMI (Cikole, Kota Sukabumi).

> **Catatan Keterbukaan Data:** Seluruh koordinat, nama tempat makan, harga, jam buka, dan faktor kemacetan pada `data/places.json` serta `graph_data.py` merupakan **data simulasi/ilustrasi**. Ganti dengan data survei lapangan dan cantumkan tanggal pengambilan data sebelum dikumpulkan/dipresentasikan.

## Struktur Modular
- `knowledge_base.py` — Basis data & aturan IF-THEN (`RJ-01..RJ-07` jalan/cuaca, `RK-01..RK-07` tempat makan)
- `inference_engine.py` — Mesin inferensi *Forward Chaining* multi-hop + pencatatan *trace* aturan
- `graph_data.py` — Graf berarah sekitar UMMI (mendukung ruas 1 arah untuk motor & atribut gang) + heuristik Haversine (menit)
- `search_algorithms.py` — Implementasi **BFS**, **UCS**, **A*** beserta metrik (`hop`, `jarak`, `waktu`, `nodes_expanded`, `max_frontier`, `exec_ms`)
- `app.py` — Server Flask & endpoint REST `/api/recommend`
- `test_algorithms.py` — Unit test validitas fisik graf, admisibilitas & konsistensi heuristik, optimalitas `A* == UCS`, serta multi-hop Forward Chaining
- `templates/index.html` — Antarmuka HTML terpisah
- `static/css/style.css` — Tema gelap kustom dengan font Poppins & Lato
- `static/js/app.js` — Visualisasi graf SVG interaktif & perbandingan metrik algoritma
- `data/places.json` — Daftar kandidat tempat makan (mudah diedit tanpa menyentuh kode logika)

## Cara Menjalankan (Windows / VS Code)
1. Ekstrak folder `ummi_makan_hemat_ai` lalu buka di **Visual Studio Code**.
2. Buka terminal di folder proyek, lalu jalankan:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Jalankan skrip pengujian algoritma (opsional namun direkomendasikan untuk bahan laporan):
   ```bash
   python test_algorithms.py
   ```
4. Jalankan server web Flask:
   ```bash
   python app.py
   ```
5. Buka browser ke `http://127.0.0.1:5000`.

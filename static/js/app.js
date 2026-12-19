let latestData = null;
let selectedRecIdx = 0;
let activeAlgo = "A*";

const form = document.getElementById("searchForm");
const algoTabs = document.getElementById("algoTabs");

form.addEventListener("submit", (e) => {
  e.preventDefault();
  runSearch();
});

algoTabs.addEventListener("click", (e) => {
  const btn = e.target.closest(".tab");
  if (!btn) return;
  activeAlgo = btn.dataset.algo;
  document.querySelectorAll(".tab").forEach((el) => el.classList.remove("active"));
  btn.classList.add("active");
  renderDetail();
});

function formatRupiah(num) {
  return "Rp" + Number(num).toLocaleString("id-ID");
}

function getPayload() {
  return {
    anggaran: Number(document.getElementById("anggaran").value),
    durasi_istirahat: Number(document.getElementById("durasi").value),
    jam_sekarang: Number(document.getElementById("jam").value),
    preferensi_menu: document.getElementById("preferensi").value,
    mode: document.getElementById("mode").value,
    cuaca: document.getElementById("cuaca").value,
    lalu_lintas: document.getElementById("lalu_lintas").value,
    wajib_pedas: document.getElementById("wajib_pedas").checked,
    wajib_berkuah: document.getElementById("wajib_berkuah").checked,
    vegetarian: document.getElementById("vegetarian").checked,
  };
}

async function runSearch() {
  const btn = document.getElementById("btnSubmit");
  btn.disabled = true;
  btn.textContent = "Memproses...";
  try {
    const res = await fetch("/api/recommend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(getPayload()),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Terjadi kesalahan server.");
    latestData = data;
    selectedRecIdx = 0;
    renderAll();
  } catch (err) {
    alert(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Jalankan Reasoning & Cari Rute";
  }
}

function renderAll() {
  if (!latestData) return;
  renderMultipliers();
  renderTrace();
  renderRecommendations();
  renderRejected();
  renderDetail();
}

function renderMultipliers() {
  const box = document.getElementById("multiplierBox");
  const closed = new Set(latestData.closed_classes || []);
  box.innerHTML = Object.entries(latestData.road_multipliers)
    .map(([kelas, val]) => {
      const isClosed = closed.has(kelas);
      return `<div class="mult-chip ${isClosed ? "closed" : ""}">
        <span>${kelas}</span>
        <strong>${isClosed ? "TUTUP" : "x" + Number(val).toFixed(2)}</strong>
      </div>`;
    })
    .join("");

  const factsBox = document.getElementById("derivedFactsBox");
  const facts = latestData.derived_facts || [];
  factsBox.innerHTML = facts.length
    ? facts.map((f) => `<span class="fact-tag">${f}</span>`).join("")
    : `<span class="subtitle">Tidak ada fakta penalti khusus aktif.</span>`;
}

function renderTrace() {
  const list = document.getElementById("traceList");
  const traces = latestData.trace || [];
  if (!traces.length) {
    list.innerHTML = `<li class="empty-state">Kondisi jalan normal (cerah &amp; lancar): semua pengali bobot default x1.00.</li>`;
    return;
  }
  list.innerHTML = traces
    .map(
      (t) => `<li class="trace-item">
        <div><span class="badge-rule">${t.rule_id}</span><strong>${t.nama}</strong> <span class="meta">(${t.tahap})</span></div>
        <div>${t.keterangan}</div>
      </li>`
    )
    .join("");
}

function renderRecommendations() {
  const recs = latestData.recommendations || [];
  document.getElementById("recCount").textContent = recs.length;
  const container = document.getElementById("recList");
  if (!recs.length) {
    container.innerHTML = `<p class="empty-state">Tidak ada tempat makan yang memenuhi semua aturan &amp; durasi istirahat. Naikkan anggaran, ubah cuaca/durasi, atau pilih kategori "Semua Kategori".</p>`;
    return;
  }
  container.innerHTML = recs
    .map(
      (r, idx) => `<article class="rec-card ${idx === selectedRecIdx ? "active" : ""}" data-idx="${idx}">
        <div class="rec-head">
          <h3>${r.nama}</h3>
          <span class="score-pill">Skor ${r.skor_aturan}</span>
        </div>
        <p class="meta">${r.kategori.replace("_", " ")} • ${r.node_label} • ${r.jam_buka}:00–${r.jam_tutup}:00</p>
        <div class="stats-mini">
          <div><b>${formatRupiah(r.harga_min)}</b>Mulai Harga</div>
          <div><b>${r.travel_one_way_min} mnt</b>1 Arah (A*)</div>
          <div><b>${r.total_cycle_min} mnt</b>Total PP+Makan</div>
        </div>
      </article>`
    )
    .join("");

  container.querySelectorAll(".rec-card").forEach((card) => {
    card.addEventListener("click", () => {
      selectedRecIdx = Number(card.dataset.idx);
      renderRecommendations();
      renderDetail();
    });
  });
}

function renderRejected() {
  const rej = latestData.rejected || [];
  document.getElementById("rejCount").textContent = rej.length;
  const container = document.getElementById("rejList");
  if (!rej.length) {
    container.innerHTML = `<p class="empty-state">Semua kandidat lolos seleksi.</p>`;
    return;
  }
  container.innerHTML = rej
    .map(
      (r) => `<div class="rej-item">
        <strong>${r.nama}</strong>
        <p>${r.rejected_reasons.join(" • ")}</p>
      </div>`
    )
    .join("");
}

function renderDetail() {
  const tbody = document.querySelector("#cmpTable tbody");
  const routeBox = document.getElementById("routeText");
  const mapCaption = document.getElementById("mapCaption");
  const cmpSubtitle = document.getElementById("cmpSubtitle");
  const recs = latestData.recommendations || [];

  if (!recs.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty-state">Pilih parameter yang lebih longgar untuk melihat perbandingan rute.</td></tr>`;
    routeBox.textContent = "Belum ada rute aktif.";
    mapCaption.textContent = "Graf aktif ditampilkan tanpa rute terpilih.";
    cmpSubtitle.textContent = "Tidak ada kandidat terpilih.";
    renderGraphSVG(null, null);
    return;
  }

  const rec = recs[selectedRecIdx];
  const results = rec.comparison.results;
  const activeRes = results.find((x) => x.algoritma === activeAlgo) || results[2];

  cmpSubtitle.textContent = `Tujuan: ${rec.nama} (${rec.node_id}) • h(UMMI) = ${rec.comparison.heuristic_start_min} mnt`;
  mapCaption.textContent = `Rute ${activeRes.algoritma}: ${activeRes.total_time_min} mnt | ${activeRes.total_dist_km} km | ${activeRes.nodes_expanded} node diekspansi`;

  tbody.innerHTML = results
    .map(
      (r) => `<tr class="${r.algoritma === activeAlgo ? "selected-row" : ""}">
        <td><strong>${r.algoritma}</strong></td>
        <td>${r.hop}</td>
        <td>${r.total_dist_km} km</td>
        <td>${r.total_time_min} mnt</td>
        <td>${r.nodes_expanded}</td>
        <td>${r.max_frontier}</td>
        <td>${r.exec_ms}</td>
      </tr>`
    )
    .join("");

  routeBox.innerHTML = `<strong>Rute ${activeRes.algoritma}:</strong> ${activeRes.path.join(" → ")}`;
  renderGraphSVG(rec.node_id, activeRes);
}

function renderGraphSVG(goalId, activeRes) {
  const svg = document.getElementById("graphSvg");
  const map = latestData.map_data;
  const nodes = map.nodes;
  const edges = map.edges;

  const lats = nodes.map((n) => n.lat);
  const lons = nodes.map((n) => n.lon);
  const minLat = Math.min(...lats);
  const maxLat = Math.max(...lats);
  const minLon = Math.min(...lons);
  const maxLon = Math.max(...lons);

  const W = 820, H = 420, PAD = 52;
  const project = (lat, lon) => {
    const x = PAD + ((lon - minLon) / Math.max(0.0001, maxLon - minLon)) * (W - PAD * 2);
    const y = PAD + ((maxLat - lat) / Math.max(0.0001, maxLat - minLat)) * (H - PAD * 2);
    return [x, y];
  };

  const pos = {};
  nodes.forEach((n) => { pos[n.id] = project(n.lat, n.lon); });

  const pathEdges = new Set();
  if (activeRes && activeRes.path.length > 1) {
    for (let i = 0; i < activeRes.path.length - 1; i++) {
      pathEdges.add(`${activeRes.path[i]}->${activeRes.path[i + 1]}`);
      pathEdges.add(`${activeRes.path[i + 1]}->${activeRes.path[i]}`);
    }
  }
  const expandedSet = new Set(activeRes ? activeRes.expanded_order : []);
  const pathNodes = new Set(activeRes ? activeRes.path : []);

  let markup = `<defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="19" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#f43f5e" />
    </marker>
  </defs>`;

  edges.forEach((e) => {
    const [x1, y1] = pos[e.from];
    const [x2, y2] = pos[e.to];
    const onPath = pathEdges.has(`${e.from}->${e.to}`);
    const stroke = onPath ? "#10b981" : e.bidirectional ? "#334155" : "#f43f5e";
    const width = onPath ? 4.5 : 1.7;
    const dash = !e.bidirectional && !onPath ? 'stroke-dasharray="6 4" marker-end="url(#arrow)"' : "";
    markup += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${width}" ${dash} stroke-linecap="round" />`;
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    markup += `<text x="${mx}" y="${my - 4}" text-anchor="middle" fill="${onPath ? "#a7f3d0" : "#64748b"}" font-size="9" font-family="Lato, sans-serif">${e.time_min.toFixed(1)}m</text>`;
  });

  nodes.forEach((n) => {
    const [x, y] = pos[n.id];
    let fill = "#1e293b";
    let stroke = "#64748b";
    let r = 10;
    if (n.id === latestData.origin) { fill = "#10b981"; stroke = "#d1fae5"; r = 14; }
    else if (n.id === goalId) { fill = "#f59e0b"; stroke = "#fef3c7"; r = 13; }
    else if (pathNodes.has(n.id)) { fill = "#059669"; stroke = "#6ee7b7"; r = 11; }
    else if (expandedSet.has(n.id)) { fill = "#0284c7"; stroke = "#7dd3fc"; r = 10.5; }

    markup += `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="2" />`;
    markup += `<text x="${x}" y="${y + r + 13}" text-anchor="middle" fill="#e2e8f0" font-size="10" font-weight="700" font-family="Poppins, sans-serif">${n.id.replace("N_", "")}</text>`;
  });

  svg.innerHTML = markup;
}

runSearch();

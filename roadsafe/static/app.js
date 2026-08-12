/* RoadSafe dashboard front-end */
const SEV_COLORS = { 1: "#38bdf8", 2: "#22c55e", 3: "#f59e0b", 4: "#ef4444" };
const charts = {};
let map, markerLayer;

const $ = (s) => document.querySelector(s);
const fmt = (n) => n.toLocaleString("en-US");

function css(v) {
  return getComputedStyle(document.documentElement).getPropertyValue(v).trim();
}

function chartDefaults() {
  Chart.defaults.color = css("--muted");
  Chart.defaults.borderColor = css("--border");
  Chart.defaults.font.family = "Inter, sans-serif";
}

function render(id, config) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($("#" + id), config);
}

const baseOpts = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: {
    x: { grid: { display: false } },
    y: { beginAtZero: true, grid: { color: css("--border") } },
  },
};

function gradient(ctx, color) {
  const g = ctx.createLinearGradient(0, 0, 0, 260);
  g.addColorStop(0, color + "cc");
  g.addColorStop(1, color + "10");
  return g;
}

function kpiCards(k) {
  const items = [
    ["Total incidents", fmt(k.total), "matching filters"],
    ["Avg severity", k.avg_severity, "scale 1–4"],
    ["Severe (3–4)", fmt(k.severe), k.severe_pct + "% of total"],
    ["Peak hour", String(k.peak_hour).padStart(2, "0") + ":00", "highest volume"],
    ["Top state", k.top_state, k.states_covered + " states covered"],
  ];
  $("#kpis").innerHTML = items
    .map(([l, v, s]) => `<div class="kpi"><span>${l}</span><strong>${v}</strong><em>${s}</em></div>`)
    .join("");
}

function drawSeverity(d) {
  render("c-severity", {
    type: "doughnut",
    data: {
      labels: d.labels,
      datasets: [{
        data: d.values,
        backgroundColor: d.labels.map((l) => SEV_COLORS[l.split(" ")[1]] || "#64748b"),
        borderWidth: 0,
        hoverOffset: 8,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false, cutout: "62%",
      plugins: { legend: { position: "bottom", labels: { boxWidth: 10, usePointStyle: true } } },
    },
  });
}

function drawMonthly(d) {
  const ctx = $("#c-monthly").getContext("2d");
  render("c-monthly", {
    type: "line",
    data: {
      labels: d.labels,
      datasets: [{
        data: d.values, fill: true, tension: 0.35, borderWidth: 2,
        borderColor: "#38bdf8", backgroundColor: gradient(ctx, "#38bdf8"),
        pointRadius: 0, pointHoverRadius: 4,
      }],
    },
    options: { ...baseOpts, scales: { ...baseOpts.scales, x: { grid: { display: false }, ticks: { maxTicksLimit: 12 } } } },
  });
}

function drawHourly(d) {
  const ctx = $("#c-hourly").getContext("2d");
  render("c-hourly", {
    type: "bar",
    data: {
      labels: d.labels,
      datasets: [{ data: d.values, backgroundColor: gradient(ctx, "#a855f7"), borderRadius: 6 }],
    },
    options: baseOpts,
  });
}

function drawDow(d) {
  render("c-dow", {
    type: "radar",
    data: {
      labels: d.labels,
      datasets: [{
        data: d.values, borderColor: "#22c55e",
        backgroundColor: "rgba(34,197,94,.18)", pointBackgroundColor: "#22c55e", borderWidth: 2,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { r: { beginAtZero: true, grid: { color: css("--border") }, angleLines: { color: css("--border") }, ticks: { display: false } } },
    },
  });
}

function drawStates(d) {
  render("c-states", {
    type: "bar",
    data: { labels: d.labels, datasets: [{ data: d.values, backgroundColor: "#38bdf8", borderRadius: 6 }] },
    options: { ...baseOpts, indexAxis: "y", scales: { x: { beginAtZero: true, grid: { color: css("--border") } }, y: { grid: { display: false } } } },
  });
}

function drawWeather(d) {
  render("c-weather", {
    type: "bar",
    data: { labels: d.labels, datasets: [{ data: d.values, backgroundColor: "#f59e0b", borderRadius: 6 }] },
    options: { ...baseOpts, indexAxis: "y", scales: { x: { beginAtZero: true, grid: { color: css("--border") } }, y: { grid: { display: false } } } },
  });
}

function drawHeatmap(cells) {
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const max = Math.max(1, ...cells.map((c) => c.v));
  const lookup = {};
  cells.forEach((c) => (lookup[c.y + "-" + c.x] = c.v));

  let html = '<div class="hm-label"></div>';
  for (let h = 0; h < 24; h++) html += `<div class="hm-label" style="text-align:center">${h % 3 === 0 ? h : ""}</div>`;
  days.forEach((day) => {
    html += `<div class="hm-label">${day}</div>`;
    for (let h = 0; h < 24; h++) {
      const v = lookup[day + "-" + h] || 0;
      const a = (v / max) * 0.92 + 0.04;
      html += `<div class="hm-cell" title="${day} ${String(h).padStart(2, "0")}:00 · ${fmt(v)} incidents" style="--cell: rgba(239,68,68,${a.toFixed(3)})"></div>`;
    }
  });
  $("#heatmap").innerHTML = html;
}

function drawMap(points) {
  if (!map) {
    map = L.map("map", { scrollWheelZoom: false }).setView([39.5, -98], 4);
    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      attribution: "&copy; OpenStreetMap, &copy; CARTO", maxZoom: 12,
    }).addTo(map);
    markerLayer = L.layerGroup().addTo(map);
  }
  markerLayer.clearLayers();
  points.forEach(([lat, lng, sev]) => {
    L.circleMarker([lat, lng], {
      radius: sev >= 3 ? 4 : 2.5, stroke: false,
      fillColor: SEV_COLORS[sev] || "#64748b", fillOpacity: 0.6,
    }).bindTooltip("Severity " + sev).addTo(markerLayer);
  });
}

function drawTable(rows) {
  $("#state-table tbody").innerHTML = rows
    .map((r) => `<tr><td>${r.State}</td><td>${fmt(r.incidents)}</td><td>${r.avg_severity}</td><td>${r.severe_pct}%</td></tr>`)
    .join("");
}

function query() {
  return new URLSearchParams({
    state: $("#f-state").value,
    severity: $("#f-severity").value,
    year: $("#f-year").value,
    daynight: $("#f-daynight").value,
  }).toString();
}

async function refresh() {
  $("#status").textContent = "Updating…";
  const res = await fetch("/api/dashboard?" + query());
  const d = await res.json();
  if (d.empty) {
    $("#status").textContent = "No incidents match these filters.";
    return;
  }
  chartDefaults();
  kpiCards(d.kpis);
  drawSeverity(d.severity);
  drawMonthly(d.monthly);
  drawHourly(d.hourly);
  drawDow(d.dow);
  drawStates(d.states);
  drawWeather(d.weather);
  drawHeatmap(d.heatmap);
  drawMap(d.points);
  drawTable(d.table);
  $("#status").textContent = `${fmt(d.kpis.total)} incidents in view`;
}

async function init() {
  const meta = await (await fetch("/api/meta")).json();
  meta.states.forEach((s) => $("#f-state").add(new Option(s, s)));
  meta.years.forEach((y) => $("#f-year").add(new Option(y, y)));
  meta.severities.forEach((s) => $("#f-severity").add(new Option("Severity " + s, s)));
  $("#source-badge").textContent =
    `${meta.source.mode === "kaggle" ? "Kaggle CSV" : "Demo sample"} · ${fmt(meta.source.rows)} rows`;

  document.querySelectorAll(".filters select").forEach((el) => el.addEventListener("change", refresh));
  $("#reset").addEventListener("click", () => {
    document.querySelectorAll(".filters select").forEach((el) => (el.value = "ALL"));
    refresh();
  });
  $("#theme-toggle").addEventListener("click", () => {
    const root = document.documentElement;
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    refresh();
  });

  await refresh();
}

init();

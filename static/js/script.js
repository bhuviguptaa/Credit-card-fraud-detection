"use strict";
const page = document.body.dataset.page;
const nf = new Intl.NumberFormat("en-US");
const $ = (id) => document.getElementById(id);
const setText = (id, v) => { const el = $(id); if (el) el.textContent = v; };
const pct = (v, d = 2) => (v * 100).toFixed(d) + "%";

function showError(msg) { const b = $("errorBox"); b.textContent = msg; b.hidden = false; }

async function api(url) {
  try {
    const res = await fetch(url);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Request failed");
    $("errorBox").hidden = true;
    return data;
  } catch (e) { showError(e.message); throw e; }
}

function formToQuery(form) {
  const p = new URLSearchParams();
  new FormData(form).forEach((v, k) => { if (v !== "") p.append(k, v); });
  return p;
}

function labelTag(v) { return v ? '<span class="tag fraud">Fraud</span>' : '<span class="tag ok">Normal</span>'; }
function flagTag(v) { return v ? '<span class="tag flag">Flagged</span>' : '<span class="tag ok">Clear</span>'; }
function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

function txnRow(r) {
  return `<tr><td>${esc(r.transaction_id)}</td><td>${esc(r.cardholder_id)}</td><td>${r.timestamp}</td><td>${esc(r.merchant_name)}</td><td>${esc(r.merchant_category)}</td><td>${nf.format(r.amount)} ${esc(r.currency)}</td><td>${labelTag(r.is_fraud)}</td><td>${flagTag(r.flagged_fraud)}</td><td>${esc(r.triggered_rules || "-")}</td></tr>`;
}

const charts = {};
function drawChart(id, config) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), config);
}
const axisOpts = { responsive: true, maintainAspectRatio: false };

/* sidebar */
$("menuBtn").onclick = () => $("sidebar").classList.toggle("open");

/* shared: sidebar data source note */
api("/api/summary").then((s) => {
  setText("sourceNote", "Data: " + s.data_source + (s.data_source.startsWith("sample") ? " (SAMPLE - download the Kaggle file)" : ""));
  if (page === "home") {
    setText("k_total", nf.format(s.total_transactions));
    setText("k_cards", nf.format(s.cardholders));
    setText("k_fraud", nf.format(s.fraud_transactions));
    setText("k_pct", s.fraud_percentage + "%");
    setText("k_period", s.date_min + " to " + s.date_max);
    setText("k_prec", pct(s.precision));
  }
}).catch(() => {});

/* dashboard */
async function initDashboard() {
  const d = await api("/api/dashboard"), s = d.summary;
  setText("k_total", nf.format(s.total_transactions));
  setText("k_fraud", nf.format(s.fraud_transactions));
  setText("k_normal", nf.format(s.normal_transactions));
  setText("k_pct", s.fraud_percentage + "%");
  setText("k_amt", nf.format(s.total_fraud_amount));
  setText("k_prec", pct(s.precision));
  setText("k_rec", pct(s.recall));
  drawChart("donutChart", { type: "doughnut", data: { labels: ["Normal", "Fraud"], datasets: [{ data: [s.normal_transactions, s.fraud_transactions], backgroundColor: ["#3d7eff", "#ff5d73"] }] }, options: axisOpts });
  drawChart("trendChart", { type: "line", data: { labels: d.trend.map((r) => r.transaction_date), datasets: [{ label: "Fraud per day", data: d.trend.map((r) => r.fraud), borderColor: "#ff5d73", backgroundColor: "rgba(255,93,115,.15)", fill: true, tension: .25, pointRadius: 0 }] }, options: axisOpts });
  const cats = d.by_category.slice(0, 10);
  drawChart("catChart", { type: "bar", data: { labels: cats.map((r) => r.merchant_category), datasets: [{ label: "Fraud transactions", data: cats.map((r) => r.fraud), backgroundColor: "#3d7eff" }] }, options: { ...axisOpts, indexAxis: "y" } });
  drawChart("hourChart", { type: "bar", data: { labels: d.by_hour.map((r) => r.transaction_hour), datasets: [{ label: "Fraud transactions", data: d.by_hour.map((r) => r.fraud), backgroundColor: "#ff8c5a" }] }, options: axisOpts });
  drawChart("bandChart", { type: "bar", data: { labels: d.by_amount_band.map((r) => r.amount_band), datasets: [{ label: "Fraud transactions", data: d.by_amount_band.map((r) => r.fraud), backgroundColor: "#2ecc8f" }] }, options: axisOpts });
}

/* paged table used by explorer and fraud detection */
function initTable(endpoint) {
  const form = $("filterForm");
  let current = 1;
  async function load() {
    const q = formToQuery(form); q.set("page", current); q.set("per_page", 25);
    const d = await api(endpoint + "?" + q);
    current = d.page;
    $("tbody").innerHTML = d.rows.length ? d.rows.map(txnRow).join("") : '<tr><td colspan="9">No transactions match these filters.</td></tr>';
    setText("pageInfo", `Page ${d.page} of ${nf.format(d.pages)}`);
    setText("resultCount", nf.format(d.total) + " matching transactions");
    $("prevBtn").disabled = d.page <= 1;
    $("nextBtn").disabled = d.page >= d.pages;
    return d;
  }
  form.onsubmit = (e) => { e.preventDefault(); current = 1; load(); };
  $("resetBtn").onclick = () => { form.reset(); current = 1; load(); };
  $("prevBtn").onclick = () => { current--; load(); };
  $("nextBtn").onclick = () => { current++; load(); };
  return load();
}

async function initFraud() {
  const d = await initTable("/api/fraud-analysis");
  const m = d.metrics;
  setText("k_prec", pct(m.precision)); setText("k_rec", pct(m.recall)); setText("k_f1", pct(m.f1));
  setText("k_flag", nf.format(m.tp + m.fp)); setText("k_tp", nf.format(m.tp)); setText("k_fp", nf.format(m.fp)); setText("k_fn", nf.format(m.fn));
  setText("cm_tn", nf.format(m.tn)); setText("cm_fp", nf.format(m.fp)); setText("cm_fn", nf.format(m.fn)); setText("cm_tp", nf.format(m.tp));
  $("ruleBody").innerHTML = d.rules.map((r) => `<tr><td>${esc(r.label)}</td><td>${nf.format(r.flagged)}</td><td>${nf.format(r.true_positives)}</td><td>${nf.format(r.false_positives)}</td><td>${pct(r.precision)}</td><td>${pct(r.recall)}</td></tr>`).join("");
  const t = d.thresholds;
  setText("thresholdNote", `High-value threshold (99th percentile): ${nf.format(t.high_value_threshold_p99.toFixed(2))}. Unusual-spend floor (90th percentile): ${nf.format(t.unusual_spend_overall_p90.toFixed(2))}.`);
}

/* cardholders */
function initCards() {
  const form = $("cardForm");
  let page_ = 1, hist = 1, selected = null;
  async function loadCards() {
    const q = formToQuery(form); q.set("page", page_);
    const d = await api("/api/cardholders?" + q);
    page_ = d.page;
    $("cardBody").innerHTML = d.rows.map((r) => `<tr><td>${esc(r.cardholder_id)}</td><td>${nf.format(r.transactions)}</td><td>${nf.format(r.avg_amount)}</td><td>${r.actual_fraud}</td><td>${r.flagged}</td><td>${r.burst_transactions}</td><td>${r.max_in_10min}</td><td>${r.unusual_spend}</td><td><button class="btn ghost" data-card="${esc(r.cardholder_id)}">View</button></td></tr>`).join("") || '<tr><td colspan="9">No cardholders found.</td></tr>';
    setText("cardInfo", `Page ${d.page} of ${d.pages}`);
    $("cardPrev").disabled = d.page <= 1; $("cardNext").disabled = d.page >= d.pages;
  }
  async function loadDetail() {
    const d = await api(`/api/cardholders/${encodeURIComponent(selected)}?page=${hist}&per_page=15`);
    hist = d.page;
    $("detail").hidden = false;
    setText("detailTitle", "Cardholder " + d.cardholder_id);
    const s = d.summary;
    const items = [["Transactions", s.transactions], ["Total amount", nf.format(s.total_amount)], ["Average", nf.format(s.average_amount)], ["Actual fraud", s.actual_fraud], ["Flagged", s.flagged], ["Burst txns", s.burst_transactions], ["Unusual spend", s.unusual_spend]];
    $("detailKpis").innerHTML = items.map(([l, v]) => `<div class="kpi"><span>${l}</span><strong>${v}</strong></div>`).join("");
    $("burstBody").innerHTML = d.bursts.map((r) => `<tr><td>${esc(r.transaction_id)}</td><td>${r.timestamp}</td><td>${esc(r.merchant_name)}</td><td>${nf.format(r.amount)}</td><td>${r.txn_count_10min}</td><td>${labelTag(r.is_fraud)}</td></tr>`).join("") || '<tr><td colspan="6">No bursts for this card.</td></tr>';
    $("unusualBody").innerHTML = d.unusual.map((r) => `<tr><td>${esc(r.transaction_id)}</td><td>${r.timestamp}</td><td>${esc(r.merchant_name)}</td><td>${nf.format(r.amount)}</td><td>${labelTag(r.is_fraud)}</td></tr>`).join("") || '<tr><td colspan="5">No unusual spend for this card.</td></tr>';
    $("historyBody").innerHTML = d.history.map((r) => `<tr><td>${esc(r.transaction_id)}</td><td>${r.timestamp}</td><td>${esc(r.merchant_name)}</td><td>${nf.format(r.amount)}</td><td>${labelTag(r.is_fraud)}</td><td>${flagTag(r.flagged_fraud)}</td></tr>`).join("");
    setText("histInfo", `Page ${d.page} of ${d.pages}`);
    $("histPrev").disabled = d.page <= 1; $("histNext").disabled = d.page >= d.pages;
  }
  form.onsubmit = (e) => { e.preventDefault(); page_ = 1; loadCards(); };
  $("cardPrev").onclick = () => { page_--; loadCards(); };
  $("cardNext").onclick = () => { page_++; loadCards(); };
  $("histPrev").onclick = () => { hist--; loadDetail(); };
  $("histNext").onclick = () => { hist++; loadDetail(); };
  $("cardBody").onclick = (e) => { const id = e.target.dataset.card; if (id) { selected = id; hist = 1; loadDetail().then(() => $("detail").scrollIntoView({ behavior: "smooth" })); } };
  loadCards();
}

/* reports */
function initReports() {
  document.querySelectorAll("[data-report]").forEach((btn) => {
    btn.onclick = () => { window.location = "/api/reports/" + btn.dataset.report + "?" + formToQuery($("reportForm")); };
  });
}

function initCheck() {
  const form = $("checkForm");
  form.onsubmit = async (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(form).entries());
    body.timestamp = body.timestamp.replace("T", " ");
    try {
      const res = await fetch("/api/check", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const d = await res.json();
      if (!res.ok) throw new Error(d.error || "Request failed");
      $("errorBox").hidden = true;
      const note = d.known_card ? `Card history used: ${nf.format(d.card_transactions)} transactions.` : "Cardholder not found in the dataset, so only the high-value rule could be evaluated.";
      $("checkResult").innerHTML = `<div class="verdict ${d.flagged ? "flag" : "clear"}">${d.flagged ? "FLAGGED: suspicious by the rules" : "CLEAR: no rule fired"}</div>` +
        d.rules.map((r) => `<div class="rule-line ${r.fired ? "fired" : ""}"><strong>${esc(r.rule)}:</strong> ${r.fired ? "fired" : "not fired"}<br><span class="muted">${esc(r.detail)}</span></div>`).join("") +
        `<p class="muted">${note}</p>`;
    } catch (err) { showError(err.message); }
  };
  $("clearBtn").onclick = () => { $("checkResult").innerHTML = '<p class="muted">Submit a transaction to see the result.</p>'; };
}

const starters = { check: initCheck, dashboard: initDashboard, transactions: () => initTable("/api/transactions"), fraud: initFraud, cardholder: initCards, reports: initReports };
if (starters[page]) starters[page]().catch(() => {});

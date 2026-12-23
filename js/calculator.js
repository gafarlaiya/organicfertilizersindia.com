/* Kisan Haat dose and pack calculator. Farmer enters the label dose; we work out total and packs. */
{
  const $ = id => document.getElementById(id);
  let mode = "spray", products = [];

  const UNIT = { liquid: "ml", solid: "g" };
  // pack label -> size in ml or g
  function packSize(label) {
    const m = String(label).match(/^([\d.]+)\s*(ml|l|g|kg)$/i);
    if (!m) return null;
    const n = parseFloat(m[1]), u = m[2].toLowerCase();
    return u === "l" || u === "kg" ? n * 1000 : n;
  }
  const fmt = (n, form) => form === "solid"
    ? (n >= 1000 ? (n / 1000).toLocaleString("en-IN", { maximumFractionDigits: 2 }) + " kg" : Math.round(n) + " g")
    : (n >= 1000 ? (n / 1000).toLocaleString("en-IN", { maximumFractionDigits: 2 }) + " L" : Math.round(n) + " ml");

  // smallest leftover first, then fewest packs (coin-change over the packs' common step)
  function bestPacks(total, sizes) {
    if (!sizes.length) return [];
    const gcd = (a, b) => b ? gcd(b, a % b) : a;
    const step = sizes.reduce((g, s) => gcd(g, Math.round(s.size)), Math.round(sizes[0].size));
    const units = sizes.map(s => Math.round(s.size) / step);
    const T = Math.ceil(total / step), M = T + Math.max(...units);
    const cnt = new Array(M + 1).fill(Infinity), last = new Array(M + 1).fill(-1);
    cnt[0] = 0;
    for (let a = 1; a <= M; a++) units.forEach((u, i) => {
      if (u <= a && cnt[a - u] + 1 < cnt[a]) { cnt[a] = cnt[a - u] + 1; last[a] = i; }
    });
    let a = T; while (a <= M && cnt[a] === Infinity) a++;
    if (a > M) return [];
    const qty = sizes.map(() => 0);
    for (let x = a; x > 0; x -= units[last[x]]) qty[last[x]]++;
    return sizes.map((s, i) => ({ label: s.label, size: s.size, qty: qty[i] })).filter(x => x.qty > 0).sort((x, y) => y.size - x.size);
  }

  function calc() {
    const p = products.find(x => x.id === $("c-product").value);
    const out = $("c-result");
    if (!p) { out.innerHTML = "<p>Choose a product.</p>"; return; }
    let total, how;
    if (mode === "spray") {
      const dose = +$("c-dose").value, count = +$("c-count").value, rounds = Math.max(1, +$("c-rounds").value || 1);
      if (!(dose > 0 && count > 0)) { out.innerHTML = "<p>Enter the dose per pump and the number of pumps.</p>"; return; }
      total = dose * count * rounds;
      how = `${dose} ${p.form === "solid" ? "g" : "ml"} × ${count} pumps × ${rounds} spray${rounds > 1 ? "s" : ""}`;
    } else {
      const d = +$("c-acre-dose").value, a = +$("c-acres").value, n = Math.max(1, +$("c-apps").value || 1);
      if (!(d > 0 && a > 0)) { out.innerHTML = "<p>Enter the dose per acre and the area.</p>"; return; }
      total = d * 1000 * a * n;
      how = `${d} ${p.form === "solid" ? "kg" : "L"} × ${a} acre × ${n} application${n > 1 ? "s" : ""}`;
    }
    const sizes = Object.keys(p.packs).map(l => ({ label: l, size: packSize(l) })).filter(x => x.size);
    const picks = bestPacks(Math.ceil(total), sizes);
    const bought = picks.reduce((s, x) => s + x.size * x.qty, 0);
    const left = bought - total;
    const pv = v => (v === null || v === undefined) ? null : (typeof v === "number" ? v : v.price ?? null);
    let cost = 0, priced = true;
    picks.forEach(x => { const v = pv(p.packs[x.label]); if (v === null) priced = false; else cost += v * x.qty; });
    const lines = picks.map(x => `<li>${x.qty} × ${x.label}</li>`).join("");
    const smallLeft = left > 0 && left <= 10;
    out.innerHTML = `
      <p class="big">You need <b>${fmt(total, p.form)}</b> of ${p.name}</p>
      <p class="muted">${how}</p>
      <p><b>Packs to buy:</b></p><ul class="benefits">${lines}</ul>
      <p class="muted">${left > 0 ? `About ${fmt(left, p.form)} will be left over.` : "No product left over."}${smallLeft ? " That is very little, so you could use slightly less in the last pump instead of buying more." : ""}</p>
      ${priced ? `<p><b>Estimated product cost: ₹${cost.toLocaleString("en-IN")}</b> plus delivery</p>` : `<p class="muted">Prices for these packs are confirmed on WhatsApp.</p>`}
      <button class="btn btn-accent" type="button" id="c-add">Add these packs to cart</button>`;
    $("c-add").onclick = () => {
      if (typeof addItems === "function") addItems(picks.map(x => ({ id: p.id, pack: x.label, qty: x.qty })));
    };
  }

  function setMode(m) {
    mode = m;
    document.querySelectorAll(".calc .tabs .chip").forEach(b => b.classList.toggle("active", b.dataset.mode === m));
    document.querySelector(".m-spray").hidden = m !== "spray";
    document.querySelector(".m-soil").hidden = m !== "soil";
    fill(); calc();
  }
  function unitLabels() {
    const p = products.find(x => x.id === $("c-product").value);
    const u = p && p.form === "solid" ? "g" : "ml";
    const lab = $("c-dose").closest("label");
    if (lab && lab.firstChild) lab.firstChild.textContent = `Dose per pump or tank, from the label (${u})`;
  }
  function fill() {
    const sel = $("c-product"), keep = sel.value;
    const list = products.filter(p => mode === "soil" || p.form === "liquid" || /soluble|powder/i.test(p.name));
    sel.innerHTML = list.map(p => `<option value="${p.id}">${p.name.replace(/</g, "&lt;")}</option>`).join("");
    if (list.some(p => p.id === keep)) sel.value = keep;
    const want = new URLSearchParams(location.search).get("product");
    if (want && list.some(p => p.id === want) && !keep) sel.value = want;
    else if (!keep) { const liq = list.find(p => p.form === "liquid"); if (liq) sel.value = liq.id; }
    unitLabels();
  }

  window.addEventListener("DOMContentLoaded", async () => {
    const db = await loadDB();
    products = db.products.filter(p => p.d2c_fit !== "Formulator / B2B only" && !p.sale_hold);
    document.querySelectorAll(".calc .tabs .chip").forEach(b => b.onclick = () => setMode(b.dataset.mode));
    document.querySelectorAll(".calc input, .calc select").forEach(el => el.addEventListener("input", calc));
    $("c-product").addEventListener("change", () => { unitLabels(); calc(); });
    fill(); calc();
  });
}

/* Kisan Haat farm calculators. Each tool runs when its container is on the page. */
window.addEventListener("DOMContentLoaded", function () {
  const $ = id => document.getElementById(id);
  const n = id => parseFloat(($(id) || {}).value) || 0;
  const fmt = (x, d = 1) => Number(x).toLocaleString("en-IN", { maximumFractionDigits: d });
  const on = (ids, fn) => { ids.forEach(i => $(i) && $(i).addEventListener("input", fn)); fn(); };

  /* plants per acre */
  if ($("pp-row")) on(["pp-row", "pp-plant", "pp-unit", "pp-area"], () => {
    const f = $("pp-unit").value === "ft" ? 0.3048 : 1;
    const r = n("pp-row") * f, p = n("pp-plant") * f, a = n("pp-area") || 1;
    const out = $("pp-out");
    if (!(r > 0 && p > 0)) { out.innerHTML = "<p>Enter row and plant spacing.</p>"; return; }
    const perAcre = 4046.8564224 / (r * p);
    out.innerHTML = `<p class="big">About <b>${fmt(perAcre, 0)}</b> plants per acre</p>
      <p class="muted">${fmt(perAcre * 2.471, 0)} per hectare · ${fmt(perAcre * a, 0)} for ${fmt(a, 2)} acre</p>`;
  });

  /* spray tank */
  if ($("st-tank")) on(["st-tank", "st-dose", "st-dunit", "st-vol", "st-acres"], () => {
    const tank = n("st-tank"), dose = n("st-dose"), vol = n("st-vol"), acres = n("st-acres");
    const out = $("st-out");
    if (!(tank > 0 && dose > 0)) { out.innerHTML = "<p>Enter tank size and the label dose.</p>"; return; }
    const perL = $("st-dunit").value === "pump15" ? dose / 15 : dose;
    const perTank = perL * tank;
    let html = `<p class="big"><b>${fmt(perTank)} ml</b> per ${fmt(tank, 0)} litre tank</p>`;
    if (vol > 0 && acres > 0) {
      const water = vol * acres, tanks = water / tank, total = perL * water;
      html += `<p>${fmt(water, 0)} litres of water for ${fmt(acres, 2)} acre, about <b>${fmt(Math.ceil(tanks), 0)}</b> tanks.</p>
               <p>Total product: <b>${total >= 1000 ? fmt(total / 1000, 2) + " litres" : fmt(total, 0) + " ml"}</b>.</p>`;
    }
    out.innerHTML = html;
  });

  /* drip run time */
  if ($("dr-water")) on(["dr-water", "dr-drippers", "dr-flow"], () => {
    const w = n("dr-water"), d = n("dr-drippers"), f = n("dr-flow"), out = $("dr-out");
    if (!(w > 0 && d > 0 && f > 0)) { out.innerHTML = "<p>Fill in all three boxes.</p>"; return; }
    const min = w / (d * f) * 60;
    out.innerHTML = `<p class="big">Run drip for about <b>${min >= 60 ? fmt(min / 60, 1) + " hours" : fmt(min, 0) + " minutes"}</b></p>
      <p class="muted">${fmt(d * f, 1)} litres per hour reach each plant.</p>`;
  });

  /* land units */
  if ($("lu-val")) {
    const U = { acre: 4046.8564224, hectare: 10000, guntha: 101.17141056, sqm: 1, sqft: 0.09290304, sqyd: 0.83612736 };
    const N = { acre: "acre", hectare: "hectare", guntha: "guntha", sqm: "sq metre", sqft: "sq feet", sqyd: "sq yard" };
    on(["lu-val", "lu-from"], () => {
      const sqm = n("lu-val") * U[$("lu-from").value];
      $("lu-out").innerHTML = '<ul class="benefits">' + Object.keys(U).map(k => `<li><b>${fmt(sqm / U[k], 3)}</b> ${N[k]}</li>`).join("") + "</ul>";
    });
  }

  /* kit finder */
  if ($("kf-crop")) {
    let kits = [];
    const run = () => {
      const crop = $("kf-crop").value, stage = $("kf-stage").value;
      let list = kits.filter(k => k.crop === crop || (crop && k.crop === "all" && $("kf-any").checked));
      if (stage) list = list.filter(k => k.stage === stage);
      list.sort((a, b) => (b.hero - a.hero) || (a.price - b.price));
      $("kf-out").innerHTML = list.length ? list.map(k => `
        <div class="card kit"><div class="body">
          <span class="tag">${k.crop === "all" ? "Any crop" : k.crop_label} · ${k.stage}</span>
          <h3><a href="${BASE}kits/${k.id}/">${k.name}</a></h3>
          <p class="kneed">${k.need}</p>
          <div class="from"><b>${inr(k.price)}</b>${k.mrp ? ` <s>${inr(k.mrp)}</s>` : ""}</div>
          <div class="kbtns"><button class="btn btn-accent" type="button" onclick="addKit('${k.id}')">Add to cart</button>
          <a class="btn btn-green" href="${BASE}kits/${k.id}/">Details</a></div>
        </div></div>`).join("") : "<p>Choose your crop to see kits.</p>";
    };
    const stages = () => {
      const crop = $("kf-crop").value;
      const st = [...new Set(kits.filter(k => k.crop === crop).map(k => k.stage))];
      $("kf-stage").innerHTML = '<option value="">All stages</option>' + st.map(s => `<option>${s}</option>`).join("");
    };
    loadKits().then(ks => {
      kits = ks.filter(k => !k.single);
      const crops = [...new Map(kits.filter(k => k.crop !== "all").map(k => [k.crop, k.crop_label])).entries()].sort((a, b) => a[1].localeCompare(b[1]));
      $("kf-crop").innerHTML = '<option value="">Choose crop</option>' + crops.map(([c, l]) => `<option value="${c}">${l}</option>`).join("");
      const want = new URLSearchParams(location.search).get("crop");
      if (want) $("kf-crop").value = want;
      stages(); run();
      $("kf-crop").addEventListener("change", () => { stages(); run(); });
      $("kf-stage").addEventListener("change", run);
      $("kf-any").addEventListener("change", run);
    });
  }

  /* site search */
  if ($("sr-q")) {
    let idx = [];
    const go = () => {
      const q = $("sr-q").value.trim().toLowerCase(), out = $("sr-out");
      if (q.length < 2) { out.innerHTML = ""; return; }
      const words = q.split(/\s+/);
      const hits = idx.map(x => ({ x, s: words.reduce((a, w) => a + (x.t.toLowerCase().includes(w) ? 3 : 0) + (x.d.toLowerCase().includes(w) ? 1 : 0), 0) }))
        .filter(h => words.every(w => (h.x.t + " " + h.x.d).toLowerCase().includes(w))).sort((a, b) => b.s - a.s).slice(0, 40);
      out.innerHTML = hits.length ? '<ul class="guide-links">' + hits.map(({ x }) => `<li><a href="${BASE}${x.u}">${x.t}</a><span>${x.k} · ${x.d}</span></li>`).join("") + "</ul>"
        : "<p>Nothing found. Try another word, or ask us on WhatsApp.</p>";
    };
    fetch(BASE + "data/search.json").then(r => r.json()).then(d => {
      idx = d;
      const q = new URLSearchParams(location.search).get("q");
      if (q) $("sr-q").value = q;
      go();
    });
    $("sr-q").addEventListener("input", go);
  }
});

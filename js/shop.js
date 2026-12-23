/* Kisan Haat shop: kits and products together, filtered by crop, stage and problem. */
(function () {
  let B = "";
  const money = n => "₹" + Number(n).toLocaleString("en-IN");
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const kitUrl = id => (window.KH_KIT_URL ? window.KH_KIT_URL(id) : `${B}kits/${id}/`);
  const prodUrl = id => `${B}product/${id}/`;
  async function init() {
    const out = document.getElementById("shop-out"); if (!out) return;
    B = document.body.dataset.base || "";
    const C = await fetch(B + "data/catalog.json").then(r => r.json());
    const $ = id => document.getElementById(id);
    $("f-crop").innerHTML = '<option value="">All crops</option>' + C.crops.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
    $("f-stage").innerHTML = '<option value="">All stages</option>' + C.stages.map(s => `<option value="${s.id}">${esc(s.name)}</option>`).join("");
    $("f-prob").innerHTML = '<option value="">Any problem</option>' + C.problems.map(s => `<option value="${s.id}">${esc(s.name)}</option>`).join("");
    const q = new URLSearchParams(location.search);
    ["crop", "stage", "prob", "type", "sort"].forEach(k => { if (q.get(k) && $("f-" + k)) $("f-" + k).value = q.get(k); });
    const items = [
      ...C.kits.map(k => ({ t: "kit", id: k.id, name: k.name, top: (k.crop === "all" ? "Any crop" : k.crop_label) + " · " + k.stage, sub: k.need, price: k.price, mrp: k.mrp, hero: k.hero, crop: k.crop, stages: k.stages, probs: k.problems, url: kitUrl(k.id) })),
      ...C.products.map(p => ({ t: "product", id: p.id, name: p.name, top: p.farmer_title, sub: p.cat_label + " · " + p.form, price: p.price, mrp: p.mrp, hero: false, crop: "all", stages: [], probs: p.problems, url: prodUrl(p.id), pack: p.pack }))
    ];
    function draw() {
      const crop = $("f-crop").value, st = $("f-stage").value, pr = $("f-prob").value, ty = $("f-type").value, so = $("f-sort").value, mx = +$("f-max").value || 0;
      let L = items.filter(x => (!ty || x.t === ty) && (!crop || x.crop === crop || x.crop === "all") && (!st || x.stages.includes(st)) && (!pr || x.probs.includes(pr)) && (!mx || (x.price && x.price <= mx)));
      if (crop) L.sort((a, b) => (a.crop === crop ? 0 : 1) - (b.crop === crop ? 0 : 1));
      const by = { best: (a, b) => (b.hero - a.hero) || (a.t === b.t ? 0 : a.t === "kit" ? -1 : 1), low: (a, b) => (a.price || 1e9) - (b.price || 1e9), high: (a, b) => (b.price || 0) - (a.price || 0), name: (a, b) => a.name.localeCompare(b.name) }[so];
      L = L.slice().sort((a, b) => (crop ? ((a.crop === crop ? 0 : 1) - (b.crop === crop ? 0 : 1)) : 0) || by(a, b));
      $("shop-count").textContent = L.length + (L.length === 1 ? " item" : " items");
      out.innerHTML = L.slice(0, 120).map(x => `<div class="card ${x.t === "kit" ? "kit" : ""}"><div class="body">
        <span class="tag">${x.t === "kit" ? "Kit" : "Product"} · ${esc(x.top)}</span>${x.hero ? ' <span class="badge">Best seller</span>' : ""}
        <h3><a href="${x.url}">${esc(x.name)}</a></h3><p class="kneed">${esc(x.sub)}</p>
        <div class="from">${x.price ? `<b>${money(x.price)}</b>${x.pack ? ` <small>(${esc(x.pack)})</small>` : ""}${x.mrp ? ` <s>${money(x.mrp)}</s> <span class="off">${Math.round((1 - x.price / x.mrp) * 100)}% off</span>` : ""}` : "<b>Price on WhatsApp</b>"}</div>
        <div class="kbtns">${x.t === "kit" ? `<button class="btn btn-accent" type="button" onclick="addKit('${x.id}')">Add to cart</button>` : ""}<a class="btn btn-green" href="${x.url}">${x.t === "kit" ? "Details" : "View and buy"}</a></div>
        </div></div>`).join("") + (L.length > 120 ? `<p>Showing the first 120. Pick a crop or stage to narrow the list.</p>` : "") + (L.length ? "" : "<p>Nothing matches. Clear a filter, or send your crop and problem on WhatsApp.</p>");
    }
    ["f-crop", "f-stage", "f-prob", "f-type", "f-sort", "f-max"].forEach(id => $(id).addEventListener("input", draw));
    draw();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();

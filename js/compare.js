/* Compare up to 3 products side by side, with the price per litre or kilo where a price is set. */
(function () {
  let B = "";
  const money = n => "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 0 });
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function perUnit(pack, price) {
    const m = String(pack).match(/([\d.]+)\s*(ml|l|g|kg)\b/i); if (!m || !price) return null;
    let q = +m[1], u = m[2].toLowerCase(); if (u === "ml") { q /= 1000; u = "l"; } if (u === "g") { q /= 1000; u = "kg"; }
    return money(price / q) + " per " + (u === "l" ? "litre" : "kg");
  }
  async function init() {
    const box = document.getElementById("cmp-out"); if (!box) return;
    B = document.body.dataset.base || "";
    const C = await fetch(B + "data/catalog.json").then(r => r.json());
    const P = C.products, sels = [1, 2, 3].map(i => document.getElementById("cmp-" + i));
    const opts = '<option value="">Choose a product</option>' + P.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
    sels.forEach(s => s.innerHTML = opts);
    const ids = (new URLSearchParams(location.search).get("ids") || "").split(",").filter(Boolean);
    if (ids[0]) { sels[0].value = ids[0]; const a = P.find(p => p.id === ids[0]); if (a) P.filter(p => p.cat_label === a.cat_label && p.id !== a.id).slice(0, 2).forEach((p, i) => sels[i + 1].value = p.id); }
    function draw() {
      const L = sels.map(s => P.find(p => p.id === s.value)).filter(Boolean);
      if (!L.length) { box.innerHTML = ""; return; }
      const row = (h, f) => `<tr><th>${h}</th>${L.map(p => `<td>${f(p)}</td>`).join("")}</tr>`;
      box.innerHTML = `<div style="overflow-x:auto"><table class="cart-table cmp">` +
        `<tr><th></th>${L.map(p => `<td><a href="${B}product/${p.id}/"><b>${esc(p.name)}</b></a></td>`).join("")}</tr>` +
        row("Best for", p => esc(p.farmer_title)) + row("Type", p => esc(p.cat_label) + " · " + esc(p.form)) +
        row("Used for", p => "<ul>" + p.benefits.slice(0, 3).map(b => `<li>${esc(b)}</li>`).join("") + "</ul>") +
        row("Crops", p => esc(p.crops.join(", "))) +
        row("Packs", p => esc(p.packs.join(", "))) +
        row("Price", p => p.price ? `${money(p.price)} (${esc(p.pack)})` : "On WhatsApp") +
        row("Price per litre or kg", p => perUnit(p.pack, p.price) || "–") +
        row("Kits with it", p => String(p.kits)) + `</table></div><p class="note">Dose comes from each label. Ask on WhatsApp which one fits your crop and stage.</p>`;
    }
    sels.forEach(s => s.onchange = draw); draw();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();

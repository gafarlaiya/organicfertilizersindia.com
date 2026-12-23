/* Crop stage calendar: the farmer picks a crop and a start date, and sees each stage with its
   usual date window and the kits made for that stage. Windows are typical; they shift with
   variety, region and season. No doses are shown. */
(function () {
  let B = "";
  // [stage, from day, to day, kit stage words]
  const G = {
    cereal: { start: "Sowing date", st: [
      ["Sowing and basal", 0, 15, /basal|sowing|seed|soil|nursery|seedling|starter/i],
      ["Tillering and early growth", 15, 45, /tiller|vegetative/i],
      ["Panicle or ear coming out", 45, 75, /panicle|reproductive|cob|flower/i],
      ["Grain filling", 75, 105, /grain|fill|cob/i],
      ["Maturity and harvest", 105, 125, /stress|maturity/i]] },
    pulse: { start: "Sowing date", st: [
      ["Sowing and basal", 0, 15, /basal|sowing|seed|soil|p-k/i],
      ["Early growth", 15, 40, /vegetative/i],
      ["Flowering", 40, 60, /flower|pod set/i],
      ["Pod and seed filling", 60, 90, /pod|seed fill|fill/i],
      ["Maturity and harvest", 90, 110, /maturity|stress/i]] },
    veg: { start: "Transplanting date", st: [
      ["Transplanting and root start", 0, 15, /nursery|transplant|basal|soil|root/i],
      ["Vegetative growth", 15, 40, /vegetative/i],
      ["Flowering and fruit set", 40, 60, /flower|fruit set/i],
      ["Fruit development", 60, 100, /fruit|quality|size/i],
      ["Picking", 100, 150, /picking|stress|full season/i]] },
    vine: { start: "Sowing date", st: [
      ["Sowing and root start", 0, 10, /nursery|transplant|basal|soil|root/i],
      ["Vine growth", 10, 30, /vegetative/i],
      ["Flowering and fruit set", 30, 45, /flower|fruit set/i],
      ["Fruit development and picking", 45, 85, /fruit|quality|full season/i]] },
    bulb: { start: "Planting date", st: [
      ["Planting and root start", 0, 20, /basal|planting|root|transplant|soil/i],
      ["Leaf growth", 20, 70, /vegetative/i],
      ["Bulb or rhizome building", 70, 140, /bulb|rhizome|sizing/i],
      ["Maturity", 140, 180, /maturity|quality|aroma/i]] },
    potato: { start: "Planting date", st: [
      ["Planting", 0, 20, /seed tuber|planting|root|basal|soil/i],
      ["Early growth", 20, 35, /vegetative|growth/i],
      ["Tuber starting", 35, 50, /initiation|tuber development/i],
      ["Tuber bulking", 50, 90, /bulking|tuber development|tuber stage|size/i],
      ["Maturity", 90, 110, /stress|maturity/i]] },
    cane: { start: "Planting date", st: [
      ["Planting and germination", 0, 30, /sett|planting|root|soil|basal/i],
      ["Tillering", 30, 120, /tiller|vegetative|nitrogen/i],
      ["Grand growth", 120, 270, /grand growth|growth/i],
      ["Maturity", 270, 360, /stress|maturity/i]] },
    cotton: { start: "Sowing date", st: [
      ["Sowing and root start", 0, 20, /basal|sowing|root|soil/i],
      ["Early growth", 20, 45, /vegetative|growth/i],
      ["Squaring", 45, 70, /squaring/i],
      ["Flowering and bolls", 70, 120, /flower|boll/i],
      ["Boll filling and late season", 120, 165, /boll|stress|late/i]] },
    spice: { start: "Sowing date", st: [
      ["Sowing and basal", 0, 15, /basal|sowing|soil|seed/i],
      ["Early growth", 15, 45, /vegetative|growth/i],
      ["Flowering", 45, 70, /flower/i],
      ["Seed filling", 70, 95, /seed|fill|quality/i],
      ["Maturity", 95, 115, /maturity|stress/i]] },
    orchard: { start: "Date of last harvest or pruning", st: [
      ["Recovery after harvest", 0, 30, /post-harvest|recovery|soil|root|basin/i],
      ["New flush and growth", 30, 120, /flush|vegetative|growth|canopy/i],
      ["Before flowering", 120, 180, /pre-flowering/i],
      ["Flowering and fruit set", 180, 210, /flower|fruit set/i],
      ["Fruit growth", 210, 300, /fruit|size|quality|export/i]] },
    banana: { start: "Planting date", st: [
      ["Planting and establishment", 0, 60, /planting|young|root|soil|basal/i],
      ["Vegetative growth", 60, 180, /vegetative|growth/i],
      ["Before shooting", 150, 210, /pre-flowering/i],
      ["Shooting and bunch set", 210, 250, /flower|fruit set/i],
      ["Bunch filling", 250, 330, /fruit|size|quality/i]] },
    estate: { start: "Start of the season", st: [
      ["Soil and root work", 0, 30, /soil|root|basin|annual|estate/i],
      ["New flush", 30, 120, /flush|vegetative|canopy/i],
      ["Main yield stage", 120, 240, /yield|quality|premium/i],
      ["After harvest", 240, 365, /post-harvest|recovery|soil/i]] }
  };
  const CROP = { mango: "orchard", citrus: "orchard", guava: "orchard", pomegranate: "orchard", grapes: "orchard", apple: "orchard",
    papaya: "banana", banana: "banana", coconut: "estate", arecanut: "estate", tea: "estate", coffee: "estate", cardamom: "estate", "betel-vine": "estate",
    paddy: "cereal", wheat: "cereal", maize: "cereal", bajra: "cereal", jowar: "cereal", ragi: "cereal", barley: "cereal", fodder: "cereal",
    soybean: "pulse", groundnut: "pulse", mustard: "pulse", castor: "pulse", sesame: "pulse", chana: "pulse", pulses: "pulse", "peas-beans": "pulse",
    tomato: "veg", brinjal: "veg", chilli: "veg", "cauliflower-cabbage": "veg", "leafy-vegetables": "veg", floriculture: "veg", polyhouse: "veg", hydroponics: "veg", strawberry: "veg", tobacco: "veg",
    cucurbits: "vine", melons: "vine", okra: "vine",
    onion: "bulb", garlic: "bulb", turmeric: "bulb", ginger: "bulb",
    potato: "potato", sugarcane: "cane", cotton: "cotton", cumin: "spice" };

  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const money = n => "₹" + Number(n).toLocaleString("en-IN");
  let LOC = "en-IN"; try { LOC = { hi: "hi-IN", gu: "gu-IN" }[localStorage.getItem("kh_lang")] || "en-IN"; } catch (e) {}
  const fmt = d => d.toLocaleDateString(LOC, { day: "numeric", month: "short" });

  async function init() {
    const box = document.getElementById("calendar"); if (!box) return;
    B = document.body.dataset.base || "";
    const [cd, kd] = await Promise.all([fetch(B + "data/crops.json").then(r => r.json()), fetch(B + "data/kits.json").then(r => r.json())]);
    const crops = cd.crops.filter(c => CROP[c.id]).sort((a, b) => a.name.localeCompare(b.name));
    const kits = kd.kits.filter(k => !k.single);
    const sel = document.getElementById("cal-crop"), date = document.getElementById("cal-date"), lab = document.getElementById("cal-start");
    sel.innerHTML = crops.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
    const want = new URLSearchParams(location.search).get("crop"); if (want && CROP[want]) sel.value = want;
    date.value = new Date().toISOString().slice(0, 10);
    const kitLink = k => (window.KH_KIT_URL ? window.KH_KIT_URL(k.id) : `${B}kits/${k.id}/`);
    function draw() {
      const g = G[CROP[sel.value]]; lab.textContent = g.start;
      const d0 = new Date(date.value + "T00:00:00"); if (isNaN(d0)) return;
      const mine = kits.filter(k => k.crop === sel.value), used = new Set(), today = new Date();
      box.innerHTML = g.st.map(([name, a, b, re]) => {
        const from = new Date(d0.getTime() + a * 864e5), to = new Date(d0.getTime() + b * 864e5);
        const now = today >= from && today <= to;
        const ks = mine.filter(k => re.test(k.stage) && !used.has(k.id)).slice(0, 4);
        ks.forEach(k => used.add(k.id));
        return `<div class="cal-stage${now ? " now" : ""}"><div class="cal-when">${fmt(from)} – ${fmt(to)}${now ? ' <span class="tag">Now</span>' : ""}</div>
          <h3>${esc(name)}</h3>` + (ks.length ? `<ul class="benefits">${ks.map(k => `<li><a href="${kitLink(k)}">${esc(k.name)}</a> · ${money(k.price)}</li>`).join("")}</ul>`
          : `<p><a href="${B}calculators/kit-finder/?crop=${sel.value}">See all kits for this crop</a></p>`) + `</div>`;
      }).join("") + `<p class="note">These dates are typical and move with your variety, region and weather. Use each product at the dose on its label. Send your crop and date on WhatsApp if you want our team to check your plan.</p>`;
    }
    sel.onchange = draw; date.onchange = draw; draw();
  }
  /* ---------- season plan: one kit per stage, booked on WhatsApp ---------- */
  async function plan() {
    const box = document.getElementById("season"); if (!box) return;
    B = document.body.dataset.base || "";
    const [cd, kd] = await Promise.all([fetch(B + "data/crops.json").then(r => r.json()), fetch(B + "data/kits.json").then(r => r.json())]);
    const crops = cd.crops.filter(c => CROP[c.id]).sort((a, b) => a.name.localeCompare(b.name));
    const kits = kd.kits.filter(k => !k.single);
    const sel = document.getElementById("sp-crop"), date = document.getElementById("sp-date"), ac = document.getElementById("sp-acres"), lab = document.getElementById("sp-start");
    sel.innerHTML = crops.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
    const want = new URLSearchParams(location.search).get("crop"); if (want && CROP[want]) sel.value = want;
    date.value = new Date().toISOString().slice(0, 10);
    const kitLink = k => (window.KH_KIT_URL ? window.KH_KIT_URL(k.id) : `${B}kits/${k.id}/`);
    let rows = [];
    function draw() {
      const g = G[CROP[sel.value]], cname = sel.options[sel.selectedIndex].text; lab.textContent = g.start;
      const d0 = new Date(date.value + "T00:00:00"); if (isNaN(d0)) return;
      const mine = kits.filter(k => k.crop === sel.value), used = new Set();
      rows = g.st.map(([name, a, b, re]) => {
        const k = mine.find(k => re.test(k.stage) && !used.has(k.id)); if (k) used.add(k.id);
        return { name, from: new Date(d0.getTime() + a * 864e5), to: new Date(d0.getTime() + b * 864e5), k };
      });
      const total = rows.reduce((s, r) => s + (r.k ? r.k.price : 0), 0);
      box.innerHTML = `<table class="cart-table"><tr><th>When</th><th>Stage</th><th>Kit</th><th>Price</th></tr>` +
        rows.map(r => `<tr><td>${fmt(r.from)} – ${fmt(r.to)}</td><td>${esc(r.name)}</td><td>${r.k ? `<a href="${kitLink(r.k)}">${esc(r.k.name)}</a>` : "Ask our team"}</td><td>${r.k ? money(r.k.price) : "–"}</td></tr>`).join("") +
        `</table><p class="cart-total">One kit per stage: ${money(total)}</p>
        <p class="note">Our team confirms how many kits your ${esc(ac.value || "?")} acres need, because coverage depends on your crop and the label dose. We send each kit before its stage.</p>
        <button class="btn btn-wa" type="button" id="sp-book">Book this plan on WhatsApp</button>`;
      document.getElementById("sp-book").onclick = () => {
        const t = `Namaste 🙏 I want a season plan\nCrop: ${cname}\nAcres: ${ac.value || "?"}\n${g.start}: ${date.value}\n` +
          rows.map(r => `• ${fmt(r.from)} – ${fmt(r.to)}: ${r.name}${r.k ? " → " + r.k.name + " (" + r.k.sku + ")" : ""}`).join("\n") +
          `\n\nPlease confirm kits for my acres and the delivery dates. My village/district: `;
        window.open("https://wa.me/919978791167?text=" + encodeURIComponent(t), "_blank");
      };
    }
    sel.onchange = draw; date.onchange = draw; ac.oninput = draw; draw();
  }
  function boot() { init(); plan(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();

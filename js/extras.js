/* Kisan Haat extras: mobile bottom bar, install as app, save for later, recently viewed,
   past orders and reorder, farmer reviews (shown only with consent). */
(function () {
  const B = (document.body && document.body.dataset.base) || "";
  const WA = "919978791167";
  const get = k => { try { return JSON.parse(localStorage.getItem(k) || "[]"); } catch (e) { return []; } };
  const put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  /* ---------- the item this page is about: product:<id> or kit:<id> ---------- */
  function pageItem() {
    const pid = document.body.dataset.pid || "";
    if (!pid) return null;
    const h1 = document.querySelector("h1");
    return { ref: pid.includes(":") ? pid : "product:" + pid, name: h1 ? h1.textContent.trim() : pid, url: location.pathname + location.search };
  }
  function hrefOf(ref) {
    const [t, id] = ref.split(":");
    if (window.KH_KIT_URL && t === "kit") return window.KH_KIT_URL(id);
    return t === "kit" ? `${B}kits/${id}/` : `${B}product/${id}/`;
  }
  window.khHref = hrefOf;

  /* ---------- recently viewed + save for later ---------- */
  function remember(item) {
    const r = get("kh_recent").filter(x => x.ref !== item.ref);
    r.unshift({ ref: item.ref, name: item.name }); put("kh_recent", r.slice(0, 12));
  }
  function isSaved(ref) { return get("kh_saved").some(x => x.ref === ref); }
  window.khToggleSave = function (btn) {
    const item = pageItem(); if (!item) return;
    let s = get("kh_saved");
    if (isSaved(item.ref)) s = s.filter(x => x.ref !== item.ref);
    else s.unshift({ ref: item.ref, name: item.name });
    put("kh_saved", s.slice(0, 50)); paintSave(btn);
  };
  function paintSave(btn) {
    const item = pageItem(); if (!btn || !item) return;
    btn.textContent = isSaved(item.ref) ? "Saved" : "Save for later";
  }
  function addSaveButton() {
    const item = pageItem(); if (!item) return;
    remember(item);
    const box = document.querySelector(".pactions"); if (!box || box.querySelector(".save-btn")) return;
    const b = document.createElement("button");
    b.type = "button"; b.className = "btn btn-ghost save-btn"; b.onclick = () => khToggleSave(b);
    box.appendChild(b); paintSave(b);
    // ask an agronomist, with the item filled in
    const ask = document.createElement("a");
    ask.className = "btn btn-ghost ask-btn"; ask.target = "_blank"; ask.rel = "noopener";
    ask.href = `https://wa.me/${WA}?text=` + encodeURIComponent(`Namaste 🙏 I have a question about ${item.name}.\nMy crop: \nStage: \nAcres: \nVillage and district: `);
    ask.textContent = "Ask an agronomist";
    box.appendChild(ask);
    // share with another farmer
    const can = document.querySelector('link[rel="canonical"]'), url = can ? can.href : location.href;
    const sh = document.createElement("a");
    sh.className = "btn btn-ghost share-btn"; sh.target = "_blank"; sh.rel = "noopener";
    sh.href = "https://wa.me/?text=" + encodeURIComponent(`${item.name} from Kisan Haat, factory-direct from Gujarat Bio Organics: ${url}`);
    sh.textContent = "Share with a farmer";
    box.appendChild(sh);
  }

  /* ---------- past orders: saved when a farmer sends an order on WhatsApp ---------- */
  window.khSaveOrder = function () {
    const c = get("ofi_cart"); if (!c.length) return;
    const o = get("kh_orders");
    o.unshift({ at: new Date().toISOString().slice(0, 10), items: c });
    put("kh_orders", o.slice(0, 10));
  };
  window.khReorder = async function (i) {
    const o = get("kh_orders")[i]; if (!o) return;
    const [db, kd] = await Promise.all([fetch(B + "data/products.json").then(r => r.json()), fetch(B + "data/kits.json").then(r => r.json())]);
    const prods = Object.fromEntries((db.products || []).map(p => [p.id, p]));
    const kits = Object.fromEntries((kd.kits || []).map(k => [k.id, k]));
    const cart = get("ofi_cart");
    o.items.forEach(it => {
      let price = null;
      if (it.key && it.key.startsWith("kit|")) { const k = kits[it.key.slice(4)]; if (!k) return; price = k.price; }
      else { const p = prods[it.id]; if (!p) return; const v = p.packs[it.pack]; price = v == null ? null : (typeof v === "number" ? v : v.price); }
      const f = cart.find(x => x.key === it.key);
      if (f) f.qty += it.qty; else cart.push(Object.assign({}, it, { price }));
    });
    put("ofi_cart", cart);
    location.href = B + "cart.html";
  };

  /* ---------- my list page ---------- */
  function list(items) {
    return items.length ? '<ul class="guide-links">' + items.map(x => `<li><a href="${hrefOf(x.ref)}">${esc(x.name)}</a></li>`).join("") + "</ul>" : "<p>Nothing here yet.</p>";
  }
  function renderMyList() {
    const el = document.getElementById("mylist"); if (!el) return;
    const o = get("kh_orders");
    el.innerHTML = `<h2 class="h2">Saved for later</h2>${list(get("kh_saved"))}
      <h2 class="h2">Recently viewed</h2>${list(get("kh_recent"))}
      <h2 class="h2">Past orders</h2>` + (o.length ? o.map((x, i) => `<div class="order-card"><b>${esc(x.at)}</b><ul>${x.items.map(it => `<li>${esc(it.name)} · ${esc(it.pack)} × ${it.qty}</li>`).join("")}</ul>
        <button class="btn btn-accent" type="button" onclick="khReorder(${i})">Reorder</button></div>`).join("") : "<p>Orders you send on WhatsApp from this phone show here, so you can order the same again in one tap.</p>");
  }

  /* ---------- reviews: only reviews with the farmer's consent are in data/reviews.json ---------- */
  async function renderReviews() {
    const item = pageItem(), host = document.querySelector(".pinfo") || document.getElementById("kitview");
    if (!item || !host || document.getElementById("reviews")) return;
    let rs = [];
    try { rs = ((await fetch(B + "data/reviews.json").then(r => r.json())).reviews || []).filter(r => r.item === item.ref && r.consent === true); } catch (e) {}
    const sec = document.createElement("section");
    sec.id = "reviews"; sec.className = "reviews";
    sec.innerHTML = `<h2 class="h2">Farmer reviews</h2>` + (rs.length ? rs.map(r => `<blockquote class="review"><p>${esc(r.text)}</p>
        <footer>${esc(r.name)}, ${esc(r.village)}${r.district ? ", " + esc(r.district) : ""} · ${esc(r.crop)} · ${esc(r.date)}</footer></blockquote>`).join("") +
        `<p class="note">Each review is one farmer's own experience on their farm. Results vary by farm, soil and season.</p>`
      : `<p>No reviews yet. Have you used this? Tell other farmers what you saw.</p>`) +
      `<a class="btn btn-green" href="${B}review/?item=${encodeURIComponent(item.ref)}&name=${encodeURIComponent(item.name)}">Write a review</a>`;
    host.appendChild(sec);
  }

  /* ---------- mobile bottom bar + install as app ---------- */
  let deferred = null;
  window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); deferred = e; document.querySelectorAll(".install-btn").forEach(b => b.hidden = false); });
  window.khInstall = async function () { if (!deferred) return; deferred.prompt(); await deferred.userChoice; deferred = null; document.querySelectorAll(".install-btn").forEach(b => b.hidden = true); };
  function bottomBar() {
    if (document.getElementById("mbar")) return;
    const bar = document.createElement("nav");
    bar.id = "mbar"; bar.className = "mbar"; bar.setAttribute("aria-label", "Quick actions");
    bar.innerHTML = `<a href="${B}cart.html">🛒<span>Cart <b class="cart-count">0</b></span></a>
      <a href="https://wa.me/${WA}?text=${encodeURIComponent("Namaste 🙏")}">💬<span>WhatsApp</span></a>
      <a href="tel:+${WA}">📞<span>Call us</span></a>
      <a href="${B}my-list/">⭐<span>My list</span></a>
      <button type="button" class="install-btn" hidden onclick="khInstall()">📲<span>Install the app</span></button>`;
    document.body.appendChild(bar);
    document.body.classList.add("has-mbar");
    if (typeof updateCartCount === "function") updateCartCount();
  }
  if ("serviceWorker" in navigator && location.protocol === "https:" && !/claude|claudeusercontent/.test(location.hostname)) {
    navigator.serviceWorker.register(B + "sw.js").catch(() => {});
  }

  /* wrap checkout so past orders are saved */
  function hookCheckout() {
    if (typeof window.checkoutWA === "function" && !window.checkoutWA._kh) {
      const orig = window.checkoutWA;
      window.checkoutWA = function () { khSaveOrder(); return orig.apply(this, arguments); };
      window.checkoutWA._kh = true;
    }
  }

  function start() {
    bottomBar(); hookCheckout(); addSaveButton(); renderReviews(); renderMyList();
    // product pages draw their buy box after prices load, so add the save button once it appears
    if (pageItem() && !document.querySelector(".save-btn")) {
      const mo = new MutationObserver(() => { if (document.querySelector(".pactions")) { addSaveButton(); if (document.querySelector(".save-btn")) mo.disconnect(); } });
      mo.observe(document.body, { childList: true, subtree: true });
      setTimeout(() => mo.disconnect(), 15000);
    }
  }
  window.khPageReady = start;  // the kit viewer calls this after it draws a kit
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();

/* Kisan Haat — storefront logic (no frameworks)
   Data lives in data/products.json. Cart lives in localStorage.
   Checkout = WhatsApp order message now; Razorpay hook ready (see checkoutRazorpay). */

const WA_FALLBACK = "919978791167";
let DB = { store: {}, products: [] };
const BASE = (document.body && document.body.dataset.base) || "";

async function loadDB() {
  if (DB.products.length) return DB;
  const res = await fetch(BASE + "data/products.json");
  DB = await res.json();
  return DB;
}

/* ---------- tracking (fires only if GA4 / Meta pixel were set in data/site.json) ---------- */
function track(name, params) {
  try { if (window.gtag) gtag("event", name, params || {}); } catch (e) {}
  const fb = { view_item: "ViewContent", add_to_cart: "AddToCart", begin_checkout: "InitiateCheckout", generate_lead: "Lead" }[name];
  try { if (window.fbq && fb) fbq("track", fb, params || {}); } catch (e) {}
}

/* ---------- helpers ---------- */
const inr = n => "₹" + Number(n).toLocaleString("en-IN");
function qs(name) { return new URLSearchParams(location.search).get(name); }

/* A pack value can be: null | 450 | {mrp: 500, price: 450} */
function packVal(v) {
  if (v === null || v === undefined) return { price: null, mrp: null };
  if (typeof v === "number") return { price: v, mrp: null };
  return { price: v.price ?? null, mrp: v.mrp ?? null };
}

function cartGet() {
  try { return JSON.parse(localStorage.getItem("ofi_cart") || "[]"); }
  catch (e) { return []; }
}
function cartSet(c) {
  try { localStorage.setItem("ofi_cart", JSON.stringify(c)); } catch (e) {}
  updateCartCount();
}
function updateCartCount() {
  const n = cartGet().reduce((s, i) => s + i.qty, 0);
  document.querySelectorAll(".cart-count").forEach(el => el.textContent = n);
}

function minPrice(p) {
  const vals = Object.values(p.packs).map(v => packVal(v).price).filter(v => v !== null);
  return vals.length ? Math.min(...vals) : null;
}

/* ---------- catalog ---------- */
function productCard(p) {
  const mp = minPrice(p);
  const priceLine = mp !== null ? `From <b>${inr(mp)}</b>` : `<b>Price on WhatsApp</b>`;
  return `
  <div class="card" data-cat="${p.category}" data-form="${p.form}">
    <a href="${BASE}product/${p.id}/">
      <div class="thumb">${p.image ? `<img src="${p.image}" alt="${p.name}" loading="lazy">` : p.icon}</div>
    </a>
    <div class="body">
      <span class="tag">${p.cat_label || (p.category === "biofertilizer" ? "Biofertilizer" : "Biostimulant")} · ${p.form}</span>
      <h3><a href="${BASE}product/${p.id}/">${p.name}</a></h3>
      <div class="from">${priceLine}</div>
      <a class="btn btn-green" href="${BASE}product/${p.id}/">View &amp; Buy</a>
    </div>
  </div>`;
}

async function renderCatalog(targetId, limit) {
  const el = document.getElementById(targetId);
  if (!el) return;
  const db = await loadDB();
  let list = db.products.filter(p => !p.sale_hold);
  if (limit) list = list.slice(0, limit);
  el.innerHTML = list.map(productCard).join("");
  updateCartCount();
}

function applyFilter(btn, value) {
  document.querySelectorAll(".filters .chip").forEach(c => c.classList.remove("active"));
  btn.classList.add("active");
  document.querySelectorAll("#catalog .card").forEach(card => {
    const show = value === "all" || card.dataset.cat === value || card.dataset.form === value;
    card.style.display = show ? "" : "none";
  });
}

/* ---------- product page ---------- */
let CURRENT = { p: null, pack: null, qty: 1 };

async function renderProduct() {
  const box = document.getElementById("buybox");
  if (!box) return;
  const db = await loadDB();
  const pid = document.body.dataset.pid || qs("id");
  const p = db.products.find(x => x.id === pid);
  if (!p) { box.innerHTML = ""; return; }
  CURRENT.p = p;
  const packs = Object.keys(p.packs);
  CURRENT.pack = packs.find(k => packVal(p.packs[k]).price !== null) || packs[0];
  CURRENT.qty = 1;
  box.innerHTML = `
      <div class="price" id="price"></div>
      <div><b>Select pack:</b></div>
      <div class="packs" id="packs">
        ${packs.map((s, i) => `<button class="pack${s === CURRENT.pack ? " active" : ""}" onclick="pickPack(this,'${s}')">${s}</button>`).join("")}
      </div>
      <div class="qty">
        <b>Qty:</b>
        <button onclick="chQty(-1)">−</button><span id="qty">1</span><button onclick="chQty(1)">+</button>
      </div>
      <div class="pactions">
        <button class="btn btn-accent" onclick="addToCart()">Add to cart</button>
        <button class="btn btn-wa" onclick="buyNowWA()">Order on WhatsApp</button>
      </div>`;
  paintPrice();
  updateCartCount();
  track("view_item", { items: [{ item_id: p.id, item_name: p.name }] });
}

/* add several packs at once (calculator, kits) */
async function addItems(list) {
  const db = await loadDB();
  const c = cartGet();
  list.forEach(it => {
    const p = db.products.find(x => x.id === it.id);
    if (!p || !it.qty) return;
    const v = packVal(p.packs[it.pack]);
    const key = p.id + "|" + it.pack;
    const found = c.find(i => i.key === key);
    if (found) found.qty += it.qty;
    else c.push({ key, id: p.id, name: p.name, pack: it.pack, price: v.price, qty: it.qty });
  });
  cartSet(c);
  track("add_to_cart", { items: list.map(i => ({ item_id: i.id, item_variant: i.pack, quantity: i.qty })) });
  location.href = BASE + "cart.html";
}

/* kits from data/kits.json */
let KITS = null;
async function loadKits() {
  if (KITS) return KITS;
  const res = await fetch(BASE + "data/kits.json");
  KITS = (await res.json()).kits;
  return KITS;
}
async function addKit(id, qty) {
  const ks = await loadKits();
  const k = ks.find(x => x.id === id);
  if (!k) return;
  const c = cartGet();
  const key = "kit|" + id;
  const found = c.find(i => i.key === key);
  if (found) found.qty += (qty || 1);
  else c.push({ key, id: "kit:" + k.sku, name: k.name, pack: k.pack, price: k.price, qty: qty || 1 });
  cartSet(c);
  track("add_to_cart", { items: [{ item_id: k.sku, item_name: k.name, price: k.price, quantity: qty || 1 }] });
  location.href = BASE + "cart.html";
}

/* fill "From ₹x" on static product cards once prices are in products.json */
async function paintCardPrices() {
  const els = document.querySelectorAll("[data-from]");
  if (!els.length) return;
  const db = await loadDB();
  els.forEach(el => {
    const p = db.products.find(x => x.id === el.dataset.from);
    const mp = p ? minPrice(p) : null;
    if (mp !== null) el.innerHTML = `From <b>${inr(mp)}</b>`;
  });
}

function paintPrice() {
  const v = packVal(CURRENT.p.packs[CURRENT.pack]);
  let html;
  if (v.price === null) {
    html = `Price on WhatsApp <small>/ ${CURRENT.pack}</small>`;
  } else if (v.mrp && v.mrp > v.price) {
    const off = Math.round((1 - v.price / v.mrp) * 100);
    html = `${inr(v.price)} <s style="color:var(--muted);font-size:1rem;font-weight:500">${inr(v.mrp)}</s> <span style="color:var(--accent);font-size:.95rem">${off}% off</span> <small>/ ${CURRENT.pack} · incl. of all taxes</small>`;
  } else {
    html = `${inr(v.price)} <small>/ ${CURRENT.pack} · incl. of all taxes</small>`;
  }
  document.getElementById("price").innerHTML = html;
}
function pickPack(btn, s) {
  CURRENT.pack = s;
  document.querySelectorAll(".pack").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  paintPrice();
}
function chQty(d) {
  CURRENT.qty = Math.max(1, CURRENT.qty + d);
  document.getElementById("qty").textContent = CURRENT.qty;
}
function addToCart() {
  const c = cartGet();
  const key = CURRENT.p.id + "|" + CURRENT.pack;
  const v = packVal(CURRENT.p.packs[CURRENT.pack]);
  const found = c.find(i => i.key === key);
  if (found) found.qty += CURRENT.qty;
  else c.push({ key, id: CURRENT.p.id, name: CURRENT.p.name, pack: CURRENT.pack,
                price: v.price, qty: CURRENT.qty });
  cartSet(c);
  track("add_to_cart", { items: [{ item_id: CURRENT.p.id, item_variant: CURRENT.pack, quantity: CURRENT.qty }] });
  location.href = BASE + "cart.html";
}
function buyNowWA() {
  track("begin_checkout", { items: [{ item_id: CURRENT.p.id, item_variant: CURRENT.pack, quantity: CURRENT.qty }] });
  const p = CURRENT.p, v = packVal(p.packs[CURRENT.pack]);
  waOrder(`Namaste 🙏 I want to order:\n• ${p.name} — ${CURRENT.pack} × ${CURRENT.qty}` +
    (v.price !== null ? ` (${inr(v.price)} each)` : " (please send price)") +
    `\n\nPlease confirm total with delivery. My address/PIN: `);
}

/* ---------- cart page ---------- */
async function renderCart() {
  const box = document.getElementById("cartbox");
  if (!box) return;
  await loadDB();
  const c = cartGet();
  if (!c.length) {
    box.innerHTML = `<p style="text-align:center;padding:40px 0">Your cart is empty. <a href="${BASE}products.html" style="color:var(--green);font-weight:700">Browse products →</a></p>`;
    updateCartCount(); return;
  }
  let total = 0, unknown = false;
  const rows = c.map((i, idx) => {
    const line = i.price !== null ? i.price * i.qty : null;
    if (line !== null) total += line; else unknown = true;
    return `<tr>
      <td><b>${i.name}</b><br><small>${i.pack}</small></td>
      <td>${i.price !== null ? inr(i.price) : "On WhatsApp"}</td>
      <td>
        <button onclick="cQty(${idx},-1)">−</button> ${i.qty} <button onclick="cQty(${idx},1)">+</button>
      </td>
      <td>${line !== null ? inr(line) : "—"}</td>
      <td><button class="rm" onclick="cRm(${idx})">Remove</button></td>
    </tr>`;
  }).join("");
  box.innerHTML = `
    <table class="cart-table">
      <tr><th>Product</th><th>Price</th><th>Qty</th><th>Total</th><th></th></tr>${rows}
    </table>
    <div class="cart-total">Total: ${inr(total)}${unknown ? " + items priced on WhatsApp" : ""}</div>
    <div class="note">${DB.store.shipping_note || ""} ${DB.store.payment_note || ""}</div>
    <div class="cart-actions">
      <button class="btn btn-wa" onclick="checkoutWA()">Confirm Order on WhatsApp</button>
      <button class="btn btn-accent" onclick="checkoutRazorpay()">Pay Online</button>
    </div>`;
  updateCartCount();
}
function cQty(i, d) { const c = cartGet(); c[i].qty = Math.max(1, c[i].qty + d); cartSet(c); renderCart(); }
function cRm(i) { const c = cartGet(); c.splice(i, 1); cartSet(c); renderCart(); }

function checkoutWA() {
  const c = cartGet();
  track("begin_checkout", { items: c.map(i => ({ item_id: i.id, item_variant: i.pack, quantity: i.qty })) });
  let total = 0;
  const lines = c.map(i => {
    const line = i.price !== null ? i.price * i.qty : null;
    if (line) total += line;
    return `• ${i.name} — ${i.pack} × ${i.qty}` + (line ? ` = ${inr(line)}` : " (send price)");
  });
  waOrder(`Namaste 🙏 My order from KisanHaat.com:\n${lines.join("\n")}\n\nItems total: ${inr(total)}\nName: \nAddress & PIN: \nPlease confirm final amount with delivery.`);
}

/* Razorpay goes live later: replace this with Razorpay Checkout (your key) or a Payment Button. */
function checkoutRazorpay() {
  const box = document.getElementById("cartbox");
  if (box && !document.getElementById("paynote")) box.insertAdjacentHTML("beforeend", '<div class="note" id="paynote">Online payment is being switched on. For now, confirm your order on WhatsApp and we will send you a secure payment link.</div>');
  checkoutWA();
}

function waOrder(text) {
  const num = (DB.store && DB.store.whatsapp) || WA_FALLBACK;
  window.open(`https://wa.me/${num}?text=${encodeURIComponent(text)}`, "_blank");
}

document.addEventListener("DOMContentLoaded", () => {
  paintCardPrices();
  renderProduct();
  renderCart();
  updateCartCount();
});

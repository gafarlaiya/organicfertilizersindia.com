#!/usr/bin/env python3
"""Build the Kisan Haat store pages from data/products.json.

Run from the repo root:  python3 tools/build_site.py
It writes index.html, products.html, cart.html, policies.html, product.html (old-link redirect),
one page per product under product/<id>/, one page per category under category/<slug>/,
sitemap.xml and robots.txt. Edit prices only in data/products.json, then run this again.
"""
import json, os, html, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://kisanhaat.com"
DATA = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))
STORE = DATA["store"]
WA = STORE.get("whatsapp", "919978791167")
BRAND = STORE.get("brand", "Kisan Haat")

def _load(name, key):
    path = os.path.join(ROOT, "data", name)
    return json.load(open(path, encoding="utf-8")).get(key, []) if os.path.exists(path) else []
GUIDES = _load("guides.json", "guides")
KITS = [k for k in _load("kits.json", "kits") if not k.get("single")]
COMBOS = [c for c in _load("combos.json", "combos") if c.get("items")]
VIDEOS = _load("videos.json", "videos")
STORIES = [x for x in _load("stories.json", "stories") if x.get("consent") is True]
SITECFG = json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "data", "site.json")) else {}

def content(rel, base):
    t = open(os.path.join(ROOT, "content", rel), encoding="utf-8").read()
    return t.replace("{{base}}", base)

# Farmer store shows only products marked good for farmers; formulator grades stay on the B2B site.
PRODUCTS = [p for p in DATA["products"] if p.get("d2c_fit") != "Formulator / B2B only" and not p.get("sale_hold")]

# farmer-facing headline and the problems each product helps with (from its own benefit list)
def farmer_info(p):
    i, c = p["id"], p.get("cat_label", "")
    if "humic" in i and "seaweed" not in i and "amino" not in i or i.startswith("humate"):
        return "Soil and root builder", ["tired-soil", "weak-roots", "transplant-shock"]
    if i.startswith(("ascophyllum", "kappaphycus", "sargassum", "spirulina")):
        return "Stress, flowering and fruit support", ["stress", "flower-drop", "small-fruit", "weak-roots"]
    if "seaweed" in i or "algal" in i or "vitamins" in i:
        return "Soil and stress support in one pass", ["tired-soil", "stress", "slow-growth"]
    if i.startswith(("protein", "amino")):
        return "Recovery and fresh growth support", ["stress", "transplant-shock", "slow-growth", "flower-drop"]
    if i.startswith("adhatoda"):
        return "Plant-based foliar input", ["slow-growth"]
    if i.startswith(("azotobacter", "azospirillum", "acetobacter", "rhizobium")):
        return "Nitrogen-fixing soil bacteria", ["slow-growth", "tired-soil"]
    if i.startswith("phosphate"):
        return "Phosphorus-releasing soil microbes", ["tired-soil", "weak-roots"]
    if i.startswith("potash"):
        return "Potash-releasing soil bacteria", ["tired-soil", "small-fruit"]
    if i.startswith("zinc"):
        return "Zinc-releasing soil bacteria", ["tired-soil", "yellow-leaves"]
    if "consortia" in i:
        return "NPK soil bacteria mix", ["tired-soil", "slow-growth"]
    if i.startswith("mycorrhiz"):
        return "Root partner fungi for phosphorus and water", ["weak-roots", "tired-soil", "stress"]
    return p.get("short", ""), []
for _p in PRODUCTS:
    _p["farmer_title"], _p["problems"] = farmer_info(_p)


CATS = [
    ("humic-fulvic-acid", "Humic and fulvic acid",
     lambda p: p["cat_label"] == "Humic and fulvic acid",
     "Humic and fulvic acids are organic compounds made from humified material. Farmers use them with "
     "fertiliser, in drip or as a soil drench to improve soil structure and keep nutrients near the roots. "
     "Choose liquid for drip and sprays, and powder or granules to mix with fertiliser."),
    ("seaweed-extract", "Seaweed extract",
     lambda p: p["cat_label"] == "Seaweed extract",
     "Seaweed extracts are made from marine algae such as Ascophyllum, Kappaphycus and Sargassum. They carry "
     "natural plant growth substances, trace elements and carbohydrates, and are mostly used as foliar "
     "sprays and in drip."),
    ("amino-acid-protein-hydrolysate", "Amino acid and protein hydrolysate",
     lambda p: p["cat_label"] == "Amino acid and protein hydrolysate",
     "Amino acids and protein hydrolysates from plant or animal sources. Farmers use them as foliar sprays and "
     "in drip, often with nutrient sprays at flowering, fruit set and during weather stress."),
    ("blended-biostimulants", "Blended biostimulants",
     lambda p: p["cat_label"] == "Blended biostimulants",
     "Ready blends that put humic acid, seaweed extract, amino acids and other inputs in one pack, so you "
     "buy and apply one product instead of several."),
    ("botanical-extracts", "Botanical extracts",
     lambda p: p["cat_label"] == "Botanical extracts",
     "Plant-based extracts such as Adhatoda vasica, made in our own plant."),
    ("biofertilisers", "Biofertilisers",
     lambda p: p["category"] == "biofertilizer",
     "Living microbes that fix nitrogen or make phosphorus, potash and zinc available to the crop. Use them as "
     "seed treatment, seedling root dip, soil application with compost or in drip. Keep them away from "
     "chemical fungicides and store them in a cool place."),
]

def cat_of(p):
    for slug, name, f, _ in CATS:
        if f(p):
            return slug, name
    return None, None

e = html.escape

def track_head():
    """GA4 and Meta pixel load only when their IDs are set in data/site.json."""
    out = ""
    v = SITECFG.get("google_site_verification")
    if v:
        out += f'<meta name="google-site-verification" content="{e(v)}">\n'
    ga = SITECFG.get("ga4_id")
    if ga:
        out += (f'<script async src="https://www.googletagmanager.com/gtag/js?id={e(ga)}"></script>\n'
                f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{e(ga)}');</script>\n")
    px = SITECFG.get("meta_pixel_id")
    if px:
        out += ("<script>!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};"
                "if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];"
                "s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');"
                f"fbq('init','{e(px)}');fbq('track','PageView');</script>\n")
    return out

def page(title, desc, body, base, canonical, extra_head="", pid="", lang="en"):
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{canonical}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}{canonical}">
<meta property="og:type" content="website">
<link rel="stylesheet" href="{base}css/style.css">
<link rel="manifest" href="{base}manifest.webmanifest">
<meta name="theme-color" content="#1d5c2f">
<link rel="apple-touch-icon" href="{base}assets/icons/icon-192.png">
{track_head()}{extra_head}</head>
<body data-base="{base}" data-pid="{e(pid)}">

<header>
  <div class="topbar">Pan-India delivery · Factory-direct from Gujarat Bio Organics · Since 2006</div>
  <div class="nav">
    <a href="{base}index.html" class="brand">{e(BRAND)}<small>by Gujarat Bio Organics Pvt. Ltd.</small></a>
    <nav class="nav-links">
      <a href="{base}shop/">Shop</a>
      <a href="{base}kits/">Kits</a>
      <a href="{base}crops/">Crop guides</a>
      <a href="{base}calculators/">Calculators</a>
      <a href="{base}search/" aria-label="Search">Search</a>
      <a href="{base}cart.html" class="cart-btn">Cart <span class="cart-count">0</span></a>
    </nav>
  </div>
</header>
{body}
<footer>
  <div class="container">
    <div class="cols">
      <div>
        <h4>{e(BRAND)}</h4>
        <p style="font-size:.85rem;opacity:.85">The farmer store of Gujarat Bio Organics Pvt. Ltd., Bhavnagar, Gujarat. We have made organic fertilisers, biostimulants and biofertilisers in our own plant since 2006.</p>
      </div>
      <div>
        <h4>Shop</h4>
        {''.join(f'<a href="{base}category/{s}/">{e(n)}</a>' for s, n, _, _ in CATS)}
      </div>
      <div>
        <h4>Help</h4>
        <a href="https://wa.me/{WA}">WhatsApp: {e(STORE.get('phone',''))}</a>
        <a href="tel:+{WA}">Call us</a>
        <a href="{base}policies.html">Shipping and returns</a>
        <a href="{base}policies.html#privacy">Privacy and terms</a>
        <a href="{base}about/">About Kisan Haat</a>
        <a href="{base}crops/">Crop guides</a>
        <a href="{base}faq/">Questions and answers</a>
        <a href="{base}crop-help/">Crop photo help</a>
        <a href="{base}calculators/crop-calendar/">Crop stage calendar</a>
        <a href="{base}my-list/">My list</a>
        <a href="{base}problems/">Shop by problem</a>
        <a href="{base}calculators/season-plan/">Season plan</a>
        <a href="{base}compare/">Compare products</a>
        <a href="{base}bulk-quote/">Large farm quote</a>
        <a href="https://b2b.gujaratbio.com">Bulk, dealer and export</a>
      </div>
    </div>
    <div class="fine">© Gujarat Bio Organics Pvt. Ltd. Results depend on crop, soil and season. Farmer experiences on this site are individual reports, not guarantees. Always follow label directions.</div>
  </div>
</footer>

<a class="wa-float" href="https://wa.me/{WA}?text=Namaste%20%F0%9F%99%8F" aria-label="WhatsApp">💬</a>
<script src="{base}js/store.js"></script>
<script src="{base}js/tools.js"></script>
<script src="{base}js/extras.js"></script>
<script src="{base}js/lang.js"></script>
</body>
</html>
"""

def _pv(v):
    if v is None: return None, None
    if isinstance(v, (int, float)): return v, None
    return v.get("price"), v.get("mrp")
def price_from(p):
    ps = [(_pv(v)[0], k) for k, v in p["packs"].items() if _pv(v)[0] is not None]
    if not ps: return "<b>Price on WhatsApp</b>"
    pr, pk = min(ps)
    return f"From <b>₹{pr:,}</b> <small>({e(pk)})</small>"
def inr(n): return f"₹{n:,}"

def card(p, base):
    img = (f'<img src="{base}{e(p["image"])}" alt="{e(p["name"])}" loading="lazy">'
           if p.get("image") else p.get("icon", ""))
    _, cname = cat_of(p)
    return f"""<div class="card" data-cat="{p['category']}" data-form="{p['form']}">
      <a href="{base}product/{p['id']}/"><div class="thumb">{img}</div></a>
      <div class="body">
        <span class="tag">{e(cname or '')} · {e(p['form'])}</span>
        <p class="ftitle">{e(p.get('farmer_title', ''))}</p>
        <h3><a href="{base}product/{p['id']}/">{e(p['name'])}</a></h3>
        <div class="from" data-from="{p['id']}">{price_from(p)}</div>
        <a class="btn btn-green" href="{base}product/{p['id']}/">View and buy</a>
      </div>
    </div>"""

def kit_card(k, base):
    off = f' <s>{inr(k["mrp"])}</s> <span class="off">{round((1 - k["price"] / k["mrp"]) * 100)}% off</span>' if k.get("mrp") else ""
    return f"""<div class="card kit" data-crop="{k['crop']}">
      <div class="body">
        <span class="tag">{e(k['crop_label'] if k['crop'] != 'all' else 'Any crop')} · {e(k['stage'])}</span>
        <h3><a href="{base}kits/{k['id']}/">{e(k['name'])}</a></h3>
        <p class="kneed">{e(k['need'])}</p>
        <div class="from"><b>{inr(k['price'])}</b>{off}</div>
        <div class="kbtns"><button class="btn btn-accent" type="button" onclick="addKit('{k['id']}')">Add to cart</button>
        <a class="btn btn-green" href="{base}kits/{k['id']}/">Details</a></div>
      </div>
    </div>"""
def crop_kits(crop, cname, base):
    ks = sorted([k for k in KITS if k["crop"] == crop], key=lambda k: (not k["hero"], k["price"]))
    if not ks: return ""
    return (f'<h2 id="kits">Kits for {e(cname.lower())}</h2><p>Ready combos for each stage, factory-direct. Each product carries its own label dose.</p>'
            f'<div class="grid">' + "".join(kit_card(k, base) for k in ks) + '</div>'
            f'<p style="margin-top:14px"><a href="{base}kits/" style="color:var(--green);font-weight:700">See kits for every crop →</a></p>')
def kits_with(pid, base):
    ks = [k for k in KITS if any(c["product"] == pid for c in k["components"])]
    ks = sorted(ks, key=lambda k: (not k["hero"], k["price"]))[:4]
    if not ks: return ""
    return '<h2 class="sec-title" style="margin-top:20px">Kits with this product</h2><div class="grid">' + "".join(kit_card(k, base) for k in ks) + "</div>"

def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>\n"

ORG = {"@type": "Organization", "name": "Gujarat Bio Organics Pvt. Ltd.", "url": "https://gujaratbio.com"}

def prod_faq(p):
    crops = ", ".join(p.get("crops", [])) or "most crops"
    return [
        (f"What is {p['name']} used for?", "It is used for " + "; ".join(b[0].lower() + b[1:] for b in p.get("benefits", [])[:3]) + "."),
        (f"Which crops can I use {p['name']} on?", f"Farmers use it on {crops}. Send your crop on WhatsApp if you are not sure."),
        ("How much should I use?", "Use the dose printed on the label for your crop and stage. Our team can work out the quantity for your acres on WhatsApp."),
        ("Can I mix it with other sprays?", p.get("mixing") or "Do a small jar test first, and ask us on WhatsApp before mixing with other products."),
        ("Will it cure pests or diseases?", "No. It supports crop nutrition and growth as its label states. It is not a pesticide or fungicide."),
    ]

# ---------- product pages ----------
for p in PRODUCTS:
    base = "../../"
    slug, cname = cat_of(p)
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    apply_block = f'<h2 class="h2">How to apply</h2><ul class="benefits">{li(p["apply"])}</ul>' if p.get("apply") else ""
    mix_block = f'<p><b>Mixing note:</b> {e(p["mixing"])}</p>' if p.get("mixing") else ""
    specs = (f'<p style="margin-top:10px"><a href="{e(p["specs_url"])}" target="_blank" rel="noopener" '
             f'style="color:var(--green);font-weight:700">Full technical specifications →</a></p>') if p.get("specs_url") else ""
    img = (f'<img src="{base}{e(p["image"])}" alt="{e(p["name"])}"><span class="img-note">Illustrative image</span>'
           if p.get("image") else p.get("icon", ""))
    related = [q for q in PRODUCTS if q is not p and cat_of(q)[0] == slug][:4]
    body = f"""
<div class="container">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › <a href="{base}category/{slug}/">{e(cname)}</a> › {e(p['name'])}</nav>
  <div class="pwrap">
    <div class="pimg">{img}</div>
    <div class="pinfo">
      <span class="tag">{e(cname)} · {e(p['form'])}</span>
      <p class="ftitle">{e(p.get('farmer_title', ''))}</p>
      <h1>{e(p['name'])}</h1>
      <p>{e(p.get('desc',''))}</p>
      <div id="buybox"><p class="note">Loading prices…</p></div>
      <h2 class="h2">Used for</h2>
      <ul class="benefits">{li(p.get('benefits', []))}</ul>
      {apply_block}
      {mix_block}
      <p style="margin-top:10px"><b>Dose:</b> {e(p.get('dose') or 'As per label. Ask on WhatsApp for your crop.')}</p>
      <div class="crops">{''.join(f'<span>{e(c)}</span>' for c in p.get('crops', []))}</div>
      {specs}
      <div class="note">Results vary by farm, soil and season. Always follow label directions.</div>
      <p style="margin-top:10px"><a href="{base}compare/?ids={p['id']}" style="color:var(--green);font-weight:700">Compare with similar products →</a></p>
    </div>
  </div>
  <section class="pfaq"><h2 class="h2">Questions farmers ask</h2>{''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in prod_faq(p))}</section>
  {kits_with(p['id'], base)}
  {('<h2 class="sec-title" style="margin-top:20px">More in ' + e(cname) + '</h2><div class="grid">' + ''.join(card(q, base) for q in related) + '</div>') if related else ''}
</div>"""
    ld = jsonld({"@context": "https://schema.org", "@type": "Product", "name": p["name"],
                 "description": p.get("desc", ""), "category": cname,
                 "brand": {"@type": "Brand", "name": "Gujarat Bio Organics"}, "manufacturer": ORG,
                 "url": f"{SITE}/product/{p['id']}/",
                 **({"offers": [{"@type": "Offer", "price": str(_pv(v)[0]), "priceCurrency": "INR", "name": k, "availability": "https://schema.org/InStock", "url": f"{SITE}/product/{p['id']}/"} for k, v in p["packs"].items() if _pv(v)[0] is not None]} if any(_pv(v)[0] is not None for v in p["packs"].values()) else {})})
    ld += jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": cname, "item": f"{SITE}/category/{slug}/"},
        {"@type": "ListItem", "position": 3, "name": p["name"]}]})
    ld += jsonld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in prod_faq(p)]})
    desc = f"Buy {p['name']} factory-direct from Gujarat Bio Organics. {p.get('short','')}. Pan-India delivery, order on WhatsApp."
    write(f"product/{p['id']}/index.html",
          page(f"{p['name']} | Buy online | {BRAND}", desc, body, base, f"/product/{p['id']}/", ld, p["id"]))

# ---------- category pages ----------
for slug, name, f, intro in CATS:
    base = "../../"
    items = [p for p in PRODUCTS if f(p)]
    body = f"""
<section>
  <div class="container">
    <nav class="crumbs"><a href="{base}index.html">Home</a> › {e(name)}</nav>
    <h1 class="sec-title">{e(name)}</h1>
    <p class="sec-sub">{e(intro)}</p>
    <p class="sec-sub" style="margin-top:-18px">{len(items)} products, made in our Bhavnagar plant and sent to your door anywhere in India.</p>
    <div class="grid">{''.join(card(p, base) for p in items)}</div>
    <div class="note" style="margin-top:28px">Not sure which one fits your crop? Send your crop, stage and problem on WhatsApp and our team will suggest a product and dose.</div>
  </div>
</section>"""
    ld = jsonld({"@context": "https://schema.org", "@type": "ItemList", "name": name, "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "url": f"{SITE}/product/{p['id']}/", "name": p["name"]}
        for i, p in enumerate(items)]})
    write(f"category/{slug}/index.html",
          page(f"{name}: buy online, factory-direct | {BRAND}",
               f"Buy {name.lower()} online from the manufacturer, Gujarat Bio Organics. {len(items)} grades, pan-India delivery, order on WhatsApp.",
               body, base, f"/category/{slug}/", ld))


# ---------- translations ----------
_I18N = json.load(open(os.path.join(ROOT, "data", "i18n.json"), encoding="utf-8")).get("langs", {}) if os.path.exists(os.path.join(ROOT, "data", "i18n.json")) else {}
ALT = {}   # english path -> {lang: path}
for _lg, _L in _I18N.items():
    for _cid in _L.get("crops", {}):
        if os.path.exists(os.path.join(ROOT, "content", _lg, "crops", f"{_cid}.html")):
            ALT.setdefault(f"/crops/{_cid}/", {})[_lg] = f"/{_lg}/crops/{_cid}/"
    for _sl in _L.get("guides", {}):
        if os.path.exists(os.path.join(ROOT, "content", _lg, "guides", f"{_sl}.html")):
            ALT.setdefault(f"/guides/{_sl}/", {})[_lg] = f"/{_lg}/guides/{_sl}/"
def hreflang(en_path):
    m = ALT.get(en_path)
    if not m: return ""
    out = f'<link rel="alternate" hreflang="en" href="{SITE}{en_path}">\n'
    out += "".join(f'<link rel="alternate" hreflang="{lg}" href="{SITE}{p}">\n' for lg, p in m.items())
    return out + f'<link rel="alternate" hreflang="x-default" href="{SITE}{en_path}">\n'
def lang_switch(en_path, base, current="en"):
    m = ALT.get(en_path)
    if not m: return ""
    names = {"en": "English", **{lg: _I18N[lg]["label"] for lg in m}}
    paths = {"en": en_path, **m}
    links = " · ".join(f'<b>{names[lg]}</b>' if lg == current else f'<a href="{base}{paths[lg].lstrip("/")}">{names[lg]}</a>' for lg in paths)
    return f'<p class="langs">{links}</p>'

# ---------- crop pillar + guides ----------
CROPS = {c["id"]: (c["name"], c["title"], c["desc"]) for c in _load("crops.json", "crops")}
def guide_links(crop, stage, base):
    return "".join(f'<li><a href="{base}guides/{g["slug"]}/">{e(g["title"])}</a><span>{e(g["desc"])}</span></li>'
                   for g in GUIDES if g["crop"] == crop and g["stage"] == stage)
for crop, (cname, ctitle, cdesc) in CROPS.items():
    base = "../../"
    body = content(f"crops/{crop}.html", base)
    import re as _re
    body = _re.sub(r"\{\{links:([a-z-]+)\}\}", lambda m: guide_links(crop, m.group(1), base), body)
    html_ = f"""
<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › <a href="{base}crops/">Crop guides</a> › {e(cname)}</nav>
  {lang_switch(f"/crops/{crop}/", base)}
  <h1>{e(ctitle)}</h1>
  {body}
  <div class="ask"><b>Something wrong with your {e(cname.lower())} crop?</b><p>Send a few photos on WhatsApp and our team will look. You can also see which kit fits each stage on the crop calendar.</p>
  <a class="btn btn-wa" href="{base}crop-help/?crop={crop}">Send crop photos</a> <a class="btn btn-green" href="{base}calculators/crop-calendar/?crop={crop}">Crop stage calendar</a></div>
  {crop_kits(crop, cname, base)}
</div></section>"""
    write(f"crops/{crop}/index.html", page(f"{ctitle} | {BRAND}", cdesc, html_, base, f"/crops/{crop}/",
          hreflang(f"/crops/{crop}/") + jsonld({"@context": "https://schema.org", "@type": "CollectionPage", "name": ctitle, "description": cdesc,
                  "hasPart": [{"@type": "Article", "headline": g["title"], "url": f"{SITE}/guides/{g['slug']}/"} for g in GUIDES if g["crop"] == crop]})))

# crop guides index
base = "../"
tiles = "".join(f'<li><a href="{base}crops/{cid}/">{e(cname)}</a><span>{e(cdesc)}</span></li>' for cid, (cname, _t, cdesc) in sorted(CROPS.items(), key=lambda kv: kv[1][0]))
write("crops/index.html", page(f"Crop guides for Indian farmers | {BRAND}",
      "Practical farming guides by crop and stage: fruits, vegetables, plantation crops, flowers, poly house and hydroponics.",
      f'<section><div class="container article"><nav class="crumbs"><a href="{base}index.html">Home</a> › Crop guides</nav><h1>Crop guides</h1><p class="lead">Practical guides for each stage of the crop, written by the Gujarat Bio Organics crop team. Pick your crop.</p><ul class="guide-links">{tiles}</ul></div></section>',
      base, "/crops/", jsonld({"@context": "https://schema.org", "@type": "CollectionPage", "name": "Crop guides"})))

for g in GUIDES:
    base = "../../"
    cname = CROPS[g["crop"]][0]
    sibs = [x for x in GUIDES if x["crop"] == g["crop"] and x is not g]
    body = content(f"guides/{g['slug']}.html", base)
    html_ = f"""
<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › <a href="{base}crops/{g['crop']}/">{e(cname)}</a> › {e(g['title'])}</nav>
  {lang_switch(f"/guides/{g['slug']}/", base)}
  <h1>{e(g['title'])}</h1>
  <p class="byline">Kisan Haat crop team, Gujarat Bio Organics · {e(g['date'])}</p>
  {body}
  <div class="ask"><b>Have a question about your crop?</b><p>Send your crop, stage and a photo on WhatsApp.</p>
  <a class="btn btn-wa" href="https://wa.me/{WA}?text={e('Namaste 🙏 I read: ' + g['title'])}">Ask on WhatsApp</a> <a class="btn btn-green" href="{base}crop-help/?crop={g['crop']}">Send crop photos</a></div>
  <h2>More {e(cname.lower())} guides</h2>
  <ul class="guide-links">{''.join(f'<li><a href="{base}guides/{x["slug"]}/">{e(x["title"])}</a></li>' for x in sibs)}</ul>
</div></section>"""
    ld = jsonld({"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["desc"],
                 "datePublished": g["date"], "author": ORG, "publisher": ORG, "mainEntityOfPage": f"{SITE}/guides/{g['slug']}/"})
    write(f"guides/{g['slug']}/index.html", page(f"{g['title']} | {BRAND}", g["desc"], html_, base, f"/guides/{g['slug']}/", hreflang(f"/guides/{g['slug']}/") + ld))

# ---------- translated crop pillars and guides ----------
LANG_URLS = []
for lg, L in _I18N.items():
    base = "../../../"
    def tlinks(crop, stage, base=base, lg=lg, L=L):
        return "".join(f'<li><a href="{base}{lg}/guides/{g["slug"]}/">{e(L["guides"][g["slug"]]["title"])}</a><span>{e(L["guides"][g["slug"]]["desc"])}</span></li>'
                       for g in GUIDES if g["crop"] == crop and g["stage"] == stage and f"/guides/{g['slug']}/" in ALT and lg in ALT[f"/guides/{g['slug']}/"])
    for crop, C in L.get("crops", {}).items():
        if lg not in ALT.get(f"/crops/{crop}/", {}): continue
        body = content(f"{lg}/crops/{crop}.html", base)
        body = _re.sub(r"\{\{links:([a-z-]+)\}\}", lambda m: tlinks(crop, m.group(1)), body)
        html_ = f"""
<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">{e(L['home'])}</a> › <a href="{base}crops/">{e(L['crop_guides'])}</a> › {e(C['name'])}</nav>
  {lang_switch(f"/crops/{crop}/", base, lg)}
  <h1>{e(C['title'])}</h1>
  {body}
</div></section>"""
        write(f"{lg}/crops/{crop}/index.html", page(f"{C['title']} | {BRAND}", C["desc"], html_, base, f"/{lg}/crops/{crop}/",
              hreflang(f"/crops/{crop}/") + jsonld({"@context": "https://schema.org", "@type": "CollectionPage", "name": C["title"], "inLanguage": lg}), lang=lg))
        LANG_URLS.append(f"/{lg}/crops/{crop}/")
    for g in GUIDES:
        T = L.get("guides", {}).get(g["slug"])
        if not T or lg not in ALT.get(f"/guides/{g['slug']}/", {}): continue
        C = L["crops"].get(g["crop"], {"name": CROPS[g["crop"]][0]})
        sibs = [x for x in GUIDES if x["crop"] == g["crop"] and x is not g and x["slug"] in L["guides"] and lg in ALT.get(f"/guides/{x['slug']}/", {})]
        body = content(f"{lg}/guides/{g['slug']}.html", base)
        html_ = f"""
<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">{e(L['home'])}</a> › <a href="{base}{lg}/crops/{g['crop']}/">{e(C['name'])}</a> › {e(T['title'])}</nav>
  {lang_switch(f"/guides/{g['slug']}/", base, lg)}
  <h1>{e(T['title'])}</h1>
  <p class="byline">{e(L['byline'])} · {e(g['date'])}</p>
  {body}
  <div class="ask"><b>{e(L['ask_title'])}</b><p>{e(L['ask_text'])}</p>
  <a class="btn btn-wa" href="https://wa.me/{WA}?text={e('Namaste 🙏 ' + T['title'])}">{e(L['ask_btn'])}</a></div>
  <h2>{e(L['more'])}</h2>
  <ul class="guide-links">{''.join(f'<li><a href="{base}{lg}/guides/{x["slug"]}/">{e(L["guides"][x["slug"]]["title"])}</a></li>' for x in sibs)}</ul>
</div></section>"""
        ld = jsonld({"@context": "https://schema.org", "@type": "Article", "headline": T["title"], "description": T["desc"], "inLanguage": lg,
                     "datePublished": g["date"], "author": ORG, "publisher": ORG, "mainEntityOfPage": f"{SITE}/{lg}/guides/{g['slug']}/"})
        write(f"{lg}/guides/{g['slug']}/index.html", page(f"{T['title']} | {BRAND}", T["desc"], html_, base, f"/{lg}/guides/{g['slug']}/", hreflang(f"/guides/{g['slug']}/") + ld, lang=lg))
        LANG_URLS.append(f"/{lg}/guides/{g['slug']}/")

# ---------- about ----------
base = "../"
write("about/index.html", page(f"About {BRAND}: vision, mission and values", "Kisan Haat is the farmer store of Gujarat Bio Organics, making organic and biological farm inputs in Bhavnagar since 2006.",
      f'<section><div class="container article"><nav class="crumbs"><a href="{base}index.html">Home</a> › About</nav><h1>About {e(BRAND)}</h1>{content("pages/about.html", base)}</div></section>',
      base, "/about/", jsonld({"@context": "https://schema.org", "@type": "AboutPage", "name": f"About {BRAND}", "about": ORG})))

# ---------- dose calculator ----------
base = "../"
calc = f"""
<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › Dose calculator</nav>
  <h1>Dose and pack calculator</h1>
  <p class="lead">Enter the dose from the label and the size of your job. The calculator works out the total quantity and the packs to buy, and puts them in your cart.</p>
  <div class="calc">
    <div class="tabs"><button class="chip active" data-mode="spray" type="button">Spray or drench (per pump)</button><button class="chip" data-mode="soil" type="button">Soil or basal (per acre)</button></div>
    <label>Product<select id="c-product"></select></label>
    <div class="m-spray">
      <label>Pump or tank size<select id="c-pump"><option value="15">15 L pump</option><option value="16">16 L pump</option><option value="20">20 L pump</option><option value="200">200 L drum</option><option value="1000">1000 L tank</option></select></label>
      <label>Dose per pump or tank, from the label (ml)<input id="c-dose" type="number" inputmode="decimal" min="0" step="any" placeholder="for example 30"></label>
      <label>Number of pumps or tanks you will spray<input id="c-count" type="number" inputmode="numeric" min="0" step="1" placeholder="for example 20"></label>
      <label>Number of sprays this season<input id="c-rounds" type="number" inputmode="numeric" min="1" step="1" value="1"></label>
    </div>
    <div class="m-soil" hidden>
      <label>Dose per acre, from the label (kg or litre)<input id="c-acre-dose" type="number" inputmode="decimal" min="0" step="any" placeholder="for example 4"></label>
      <label>Area (acres)<input id="c-acres" type="number" inputmode="decimal" min="0" step="any" placeholder="for example 2.5"></label>
      <label>Number of applications this season<input id="c-apps" type="number" inputmode="numeric" min="1" step="1" value="1"></label>
    </div>
    <div id="c-result" class="result" aria-live="polite"><p>Fill in the dose and size of your job to see what to buy.</p></div>
  </div>
  <div class="note">Always use the dose on the product label or the one our team gives you for your crop. If you are not sure of the dose, ask on WhatsApp before you buy.</div>
</div></section>
<script src="{base}js/calculator.js"></script>"""
write("dose-calculator/index.html", page(f"Fertiliser dose and pack calculator | {BRAND}",
      "Work out how much biostimulant or biofertiliser you need for your pump size, number of pumps or acres, and which packs to buy.",
      calc, base, "/dose-calculator/", jsonld({"@context": "https://schema.org", "@type": "WebApplication", "name": "Dose and pack calculator",
      "applicationCategory": "UtilityApplication", "operatingSystem": "Any", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}})))

# ---------- kits (from data/kits.json, made by tools/import_catalogue.py) ----------
base = "../../"
BYID = {p["id"]: p for p in PRODUCTS}
for k in KITS:
    comps = "".join(
        (f'<li><a href="{base}product/{c["product"]}/">{e(BYID[c["product"]]["name"])}</a></li>' if c["product"] in BYID else f'<li>{e(c["name"])}</li>')
        for c in k["components"])
    crop_link = (f'<a href="{base}crops/{k["crop"]}/">{e(k["crop_label"])}</a>' if k["crop"] in CROPS else ("Any crop" if k["crop"] == "all" else e(k["crop_label"])))
    off = f' <s>{inr(k["mrp"])}</s> <span class="off">{round((1 - k["price"] / k["mrp"]) * 100)}% off</span>' if k.get("mrp") else ""
    sibs = [x for x in KITS if x["crop"] == k["crop"] and x is not k][:4]
    body = f"""
<div class="container">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › <a href="{base}kits/">Kits</a> › {e(k['name'])}</nav>
  <div class="pinfo kitpage">
    <span class="tag">{crop_link} · {e(k['stage'])}</span>
    <h1>{e(k['name'])}</h1>
    <p class="lead">{e(k['need'])}.</p>
    <div class="price">{inr(k['price'])}{off} <small>/ kit · incl. of all taxes</small></div>
    <div class="fields"><div><b>What's inside</b><ul class="benefits">{comps}</ul></div><div><b>Pack</b><p>{e(k['pack'])}</p></div></div>
    <div class="pactions">
      <button class="btn btn-accent" type="button" onclick="addKit('{k['id']}')">Add to cart</button>
      <a class="btn btn-wa" href="https://wa.me/{WA}?text={e('Namaste 🙏 I want to order: ' + k['name'] + ' (' + k['sku'] + '). My village/district and acres: ')}">Order on WhatsApp</a>
    </div>
    <h2 class="h2">How to use</h2>
    <p>Use each product at the dose on its own label, for the stage named above. Not sure how many kits your acres need? Send your crop, acres and stage on WhatsApp and our team will tell you.</p>
    <div class="note">Results vary by farm, soil and season. This kit supports crop nutrition and soil biology as each label states. It is not a pest or disease cure and does not replace your other fertilisers unless our team advises so for your field.</div>
  </div>
  {('<h2 class="sec-title" style="margin-top:28px">More kits for ' + e(k['crop_label'] if k['crop'] != 'all' else 'any crop') + '</h2><div class="grid">' + ''.join(kit_card(x, base) for x in sibs) + '</div>') if sibs else ''}
</div>"""
    ld = jsonld({"@context": "https://schema.org", "@type": "Product", "name": k["name"], "sku": k["sku"],
                 "description": f"{k['need']}. Kit of {', '.join(c['name'] for c in k['components'])}.",
                 "brand": {"@type": "Brand", "name": "Gujarat Bio Organics"}, "manufacturer": ORG,
                 "offers": {"@type": "Offer", "price": str(k["price"]), "priceCurrency": "INR", "availability": "https://schema.org/InStock", "url": f"{SITE}/kits/{k['id']}/"}})
    write(f"kits/{k['id']}/index.html", page(f"{k['name']} | {BRAND}",
          f"{k['need']}. {len(k['components'])} products for {k['crop_label'] if k['crop'] != 'all' else 'any crop'} at {k['stage'].lower()}. {inr(k['price'])}, factory-direct.",
          body, base, f"/kits/{k['id']}/", ld, f"kit:{k['id']}"))

# kits index
base = "../"
crop_order = [c for c in dict.fromkeys(k["crop"] for k in KITS) if c != "all"]
labels = {k["crop"]: k["crop_label"] for k in KITS}
chips = '<a class="chip" href="#all">Any crop</a> ' + " ".join(f'<a class="chip" href="#{c}">{e(labels[c])}</a>' for c in sorted(crop_order, key=lambda c: labels[c]))
sections = f'<h2 class="sec-title" id="all">Kits for any crop</h2><div class="grid">' + "".join(kit_card(k, base) for k in KITS if k["crop"] == "all") + "</div>"
for c in sorted(crop_order, key=lambda c: labels[c]):
    sections += f'<h2 class="sec-title" id="{c}" style="margin-top:28px">{e(labels[c])}</h2>'
    if c in CROPS: sections += f'<p class="sec-sub"><a href="{base}crops/{c}/" style="color:var(--green);font-weight:700">{e(labels[c])} growing guides →</a></p>'
    sections += '<div class="grid">' + "".join(kit_card(k, base) for k in KITS if k["crop"] == c) + "</div>"
heroes = "".join(kit_card(k, base) for k in KITS if k["hero"])
write("kits/index.html", page(f"Crop kits: stage-wise biostimulant and biofertiliser combos | {BRAND}",
      f"{len(KITS)} crop and stage kits of biostimulants and biofertilisers, factory-direct from Gujarat Bio Organics. Pan-India delivery.",
      f'<section><div class="container"><nav class="crumbs"><a href="{base}index.html">Home</a> › Kits</nav><h1 class="sec-title">Crop kits</h1><p class="sec-sub">Ready combos for your crop and stage. Each product inside carries its own label dose.</p><p style="text-align:center;margin:0 0 18px"><a class="btn btn-green" href="{base}calculators/kit-finder/">Find the kit for my crop</a></p><h2 class="sec-title">Best sellers</h2><div class="grid">{heroes}</div><p class="chips" style="margin:26px 0 6px">{chips}</p>{sections}</div></section>',
      base, "/kits/", jsonld({"@context": "https://schema.org", "@type": "CollectionPage", "name": "Crop kits"})))

# ---------- calculators ----------
def calc_page(path, title, desc, intro, form, depth=2):
    base = "../" * depth
    body = f"""<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › <a href="{base}calculators/">Calculators</a> › {e(title)}</nav>
  <h1>{e(title)}</h1><p class="lead">{intro}</p>
  <div class="calc">{form}</div>
  <p style="margin-top:16px"><a href="{base}calculators/" style="color:var(--green);font-weight:700">← All calculators</a></p>
</div></section>"""
    xh = (f'<script defer src="{base}js/calendar.js"></script>\n' if path.endswith(("crop-calendar", "season-plan")) else
          f'<script defer src="{base}js/weather.js"></script>\n' if path.endswith("spray-weather") else "")
    write(f"{path}/index.html", page(f"{title} | {BRAND}", desc, body, base, f"/{path}/",
          xh + jsonld({"@context": "https://schema.org", "@type": "WebApplication", "name": title, "applicationCategory": "UtilityApplication", "operatingSystem": "Any",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}})))
TOOLS = [
 ("calculators/kit-finder", "Kit finder", "Pick your crop and stage to see the kits made for it, with prices.",
  "Pick your crop and its stage. You will see the kits made for it, with prices, and can add them to your cart.",
  '<label>Crop<select id="kf-crop"></select></label><label>Stage<select id="kf-stage"></select></label>'
  '<label style="display:flex;gap:8px;align-items:center;font-weight:500"><input type="checkbox" id="kf-any" style="width:auto"> Also show kits for any crop</label>'
  '</div><div class="grid" id="kf-out" style="margin-top:16px"><p>Loading kits…</p>'),
 ("calculators/crop-calendar", "Crop stage calendar", "Pick your crop and sowing, planting or pruning date to see each stage, its usual dates and the kits for it.",
  "Pick your crop and the date you sowed, planted or last pruned. You will see each stage with its usual dates and the kits made for it. Dates are typical and move with variety, region and weather.",
  '<label>Crop<select id="cal-crop"></select></label><label><span id="cal-start">Sowing, planting or pruning date</span><input id="cal-date" type="date"></label>'
  '</div><div id="calendar" class="calendar" style="margin-top:16px"><p>Loading…</p>'),
 ("calculators/season-plan", "Season plan", "Plan one kit for each stage of your crop, with dates, and book the whole season on WhatsApp.",
  "Pick your crop, acres and the date you sow, plant or prune. You will see one kit for each stage with its usual dates, and you can book the season on WhatsApp. Our team confirms the kits for your acres.",
  '<label>Crop<select id="sp-crop"></select></label><label>Acres<input id="sp-acres" type="number" inputmode="decimal" step="any" value="1"></label>'
  '<label><span id="sp-start">Sowing, planting or pruning date</span><input id="sp-date" type="date"></label>'
  '</div><div id="season" style="margin-top:16px"><p>Loading…</p>'),
 ("calculators/spray-weather", "Spray-day weather check", "Rain and wind for your village over the next 3 days, with the good hours to spray.",
  "Type your village or nearest town. You will see the hours over the next 3 days with no rain, low wind and no extreme heat, which are the better hours to spray.",
  '<label>Village or town<input id="sw-place" placeholder="for example Mahuva"></label>'
  '<button class="btn btn-green" type="button" onclick="khSprayWeather()">Check weather</button>'
  '</div><div id="sw-out" style="margin-top:16px">'),
 ("dose-calculator", "Dose and pack calculator", "Work out how much product you need for your pump or acres, and which packs to buy.", "", ""),
 ("calculators/spray-tank", "Spray tank mix calculator", "How much product to add per tank, how many tanks for your acres and the total product needed.",
  "Enter the label dose and your tank size. Add your spray water per acre to see the tanks and total product for your field.",
  '<label>Tank or drum size (litres)<input id="st-tank" type="number" inputmode="decimal" value="200"></label>'
  '<label>Label dose<input id="st-dose" type="number" inputmode="decimal" step="any" placeholder="for example 2"></label>'
  '<label>Dose is given<select id="st-dunit"><option value="perL">ml per litre of water</option><option value="pump15">ml per 15 litre pump</option></select></label>'
  '<label>Spray water per acre (litres)<input id="st-vol" type="number" inputmode="decimal" placeholder="for example 200"></label>'
  '<label>Acres<input id="st-acres" type="number" inputmode="decimal" step="any" placeholder="for example 2"></label>'
  '<div id="st-out" class="result"></div>'),
 ("calculators/plants-per-acre", "Plants per acre calculator", "Count plants or trees per acre and hectare from row and plant spacing.",
  "Enter the distance between rows and between plants in a row. Useful when a dose is given per plant or per tree.",
  '<label>Spacing in<select id="pp-unit"><option value="ft">feet</option><option value="m">metres</option></select></label>'
  '<label>Row to row<input id="pp-row" type="number" inputmode="decimal" step="any" placeholder="for example 5"></label>'
  '<label>Plant to plant<input id="pp-plant" type="number" inputmode="decimal" step="any" placeholder="for example 1.5"></label>'
  '<label>Your area (acres)<input id="pp-area" type="number" inputmode="decimal" step="any" value="1"></label>'
  '<div id="pp-out" class="result"></div>'),
 ("calculators/drip-time", "Drip run time calculator", "How long to run drip irrigation to give each plant the water it needs.",
  "Enter how much water each plant needs per day, the drippers per plant and each dripper's flow.",
  '<label>Water per plant per day (litres)<input id="dr-water" type="number" inputmode="decimal" step="any" placeholder="for example 20"></label>'
  '<label>Drippers per plant<input id="dr-drippers" type="number" inputmode="numeric" placeholder="for example 2"></label>'
  '<label>Flow per dripper (litres per hour)<input id="dr-flow" type="number" inputmode="decimal" step="any" placeholder="for example 4"></label>'
  '<div id="dr-out" class="result"></div>'),
 ("calculators/land-units", "Land unit converter", "Convert between acre, hectare, guntha, square metre, square feet and square yard.",
  "Enter an area to see it in every unit. Local units like bigha and vigha differ from state to state, so they are not included.",
  '<label>Area<input id="lu-val" type="number" inputmode="decimal" step="any" value="1"></label>'
  '<label>Unit<select id="lu-from"><option value="acre">acre</option><option value="hectare">hectare</option><option value="guntha">guntha</option><option value="sqm">sq metre</option><option value="sqft">sq feet</option><option value="sqyd">sq yard</option></select></label>'
  '<div id="lu-out" class="result"></div>'),
]
for path, title, desc, intro, form in TOOLS:
    if form: calc_page(path, title, desc, intro, form)
base = "../"
tiles = "".join(f'<li><a href="{base}{p}/">{e(t)}</a><span>{e(d)}</span></li>' for p, t, d, *_ in TOOLS)
write("calculators/index.html", page(f"Farm calculators | {BRAND}", "Free farm calculators: kit finder, dose and pack, spray tank mix, plants per acre, drip run time and land units.",
      f'<section><div class="container article"><nav class="crumbs"><a href="{base}index.html">Home</a> › Calculators</nav><h1>Farm calculators</h1><p class="lead">Free tools for planning sprays, irrigation and purchases. They do the maths. The dose always comes from the product label or our team.</p><ul class="guide-links">{tiles}</ul></div></section>',
      base, "/calculators/"))

# ---------- search ----------
IDX = ([{"t": p["name"], "d": p.get("short", ""), "k": "Product", "u": f"product/{p['id']}/"} for p in PRODUCTS] +
       [{"t": k["name"], "d": f"{k['crop_label']} · {k['stage']} · {k['need']}", "k": "Kit", "u": f"kits/{k['id']}/"} for k in KITS] +
       [{"t": g["title"], "d": g["desc"], "k": "Guide", "u": f"guides/{g['slug']}/"} for g in GUIDES] +
       [{"t": v[1], "d": v[2], "k": "Crop", "u": f"crops/{c}/"} for c, v in CROPS.items()] +
       [{"t": t, "d": d, "k": "Calculator", "u": f"{p}/"} for p, t, d, *_ in TOOLS])
write("data/search.json", json.dumps(IDX, ensure_ascii=False))
base = "../"
write("search/index.html", page(f"Search | {BRAND}", "Search products, crop kits, guides and calculators.",
      f'<section><div class="container article"><h1>Search</h1><div class="calc"><label>What are you looking for?<input id="sr-q" type="search" placeholder="for example mango flowering, humic acid, potato kit" autofocus></label></div><div id="sr-out"></div></div></section>',
      base, "/search/"))

# ---------- FAQ ----------
FAQ = [
 ("How do I order?", "Add products or kits to your cart and press Confirm order on WhatsApp. Our team confirms the total with delivery and sends a payment link. You can also order directly on WhatsApp."),
 ("Do you deliver to my village?", "We send across India by courier and transport. Send your PIN code on WhatsApp and we will confirm delivery for your area."),
 ("How do I pay?", "For now, our team confirms your order on WhatsApp and sends a secure payment link. Online payment on the site is being switched on."),
 ("How much should I use?", "Use the dose on each product's label. If you are not sure for your crop and stage, send your crop, acres and stage on WhatsApp and our team will tell you. Our dose calculator then works out the packs to buy."),
 ("Which kit is right for my crop?", "Use the kit finder: pick your crop and stage, and you will see the kits made for it. You can also send a photo of your crop on WhatsApp."),
 ("Can I mix these with my sprays?", "Read each label first, and do a small jar test with the same water before mixing products in one tank. Do not mix products the label says to keep apart."),
 ("Will this replace my fertiliser?", "No. Biostimulants and biofertilisers support crop nutrition and soil biology as each label states. Ask our team before reducing any fertiliser on your field."),
 ("Do you guarantee results?", "No one can guarantee yield, because weather, soil and care change results. Farmer stories on this site are each farmer's own experience."),
 ("Who makes these products?", "Gujarat Bio Organics Pvt. Ltd., in its own plant in Bhavnagar, Gujarat, since 2006."),
 ("I am a dealer, FPO or bulk buyer.", "Please visit b2b.gujaratbio.com or message us on WhatsApp for bulk, private label and export enquiries."),
]
base = "../"
qa = "".join(f'<h2>{e(q)}</h2><p>{e(a)}</p>' for q, a in FAQ)
write("faq/index.html", page(f"Questions and answers | {BRAND}", "How to order, delivery, payment, doses, kits and more at Kisan Haat.",
      f'<section><div class="container article"><nav class="crumbs"><a href="{base}index.html">Home</a> › Questions and answers</nav><h1>Questions and answers</h1>{qa}<div class="ask"><b>Still have a question?</b><p>Send it on WhatsApp.</p><a class="btn btn-wa" href="https://wa.me/{WA}">Ask on WhatsApp</a></div></div></section>',
      base, "/faq/", jsonld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]})))

# ---------- videos and stories (only when data has entries) ----------
if VIDEOS:
    base = "../"
    cards = "".join(f'<figure class="vid"><video controls preload="none" src="{e(v["src"])}" poster="{e(v.get("poster",""))}"></video><figcaption>{e(v["title"])}</figcaption></figure>' for v in VIDEOS)
    write("videos/index.html", page(f"Field videos | {BRAND}", "Real field videos from farms using Gujarat Bio Organics inputs.",
          f'<section><div class="container"><h1 class="sec-title">Field videos</h1><div class="grid">{cards}</div></div></section>', base, "/videos/"))
if STORIES:
    base = "../"
    cards = "".join(f'<article class="step story"><p>“{e(x["quote"])}”</p><b>{e(x["farmer_name"])}, {e(x["village"])}, {e(x.get("district",""))}</b><small>{e(x["crop"])} · {e(x.get("season",""))}</small></article>' for x in STORIES)
    write("stories/index.html", page(f"Farmer stories | {BRAND}", "Farmers share their own experiences in their own words.",
          f'<section><div class="container"><h1 class="sec-title">Farmer stories</h1><p class="sec-sub">Each story is one farmer\'s own experience. Results vary by farm, soil and season.</p><div class="steps">{cards}</div></div></section>', base, "/stories/"))

# ---------- home ----------
base = ""
cat_tiles = "".join(
    f'<a class="step cat-tile" href="category/{s}/"><b>{e(n)}</b><p>{sum(1 for p in PRODUCTS if f(p))} products</p></a>'
    for s, n, f, _ in CATS)
home = f"""
<section class="hero">
  <div class="container">
    <h1>Farm inputs straight from the factory to your farm</h1>
    <p>{len(PRODUCTS)} biostimulants and biofertilisers made in our own Gujarat plant since 2006: humic acid, seaweed extract, amino acids, biofertilisers and more. No dealer margin. Delivered anywhere in India.</p>
    <div class="badges">
      <span>Manufacturer, not trader</span>
      <span>250 ml to 25 kg packs</span>
      <span>Order on WhatsApp</span>
    </div>
    <a href="calculators/kit-finder/" class="btn btn-accent">Find the kit for my crop</a>
    <a href="products.html" class="btn btn-outline">Shop all products</a>
    <a href="https://wa.me/{WA}?text=Namaste%20%F0%9F%99%8F%20I%20want%20to%20know%20about%20your%20products" class="btn btn-outline">Ask on WhatsApp</a>
  </div>
</section>

<div class="trust">
  <div class="container">
    <div class="t"><div class="ic">🏭</div><b>Since 2006</b><p>Made in our own plant in Bhavnagar, Gujarat</p></div>
    <div class="t"><div class="ic">🌾</div><b>Factory-direct</b><p>No distributor or dealer margin on your bill</p></div>
    <div class="t"><div class="ic">🚚</div><b>Pan-India</b><p>Doorstep delivery to every state</p></div>
    <div class="t"><div class="ic">💬</div><b>Crop advice</b><p>Help on WhatsApp before and after you buy</p></div>
  </div>
</div>

<section id="kits">
  <div class="container">
    <h2 class="sec-title">Best-selling crop kits</h2>
    <p class="sec-sub">Ready combos for your crop and stage, factory-direct.</p>
    <div class="grid">""" + "".join(kit_card(k, "") for k in [k for k in KITS if k["hero"]][:8]) + f"""</div>
    <p style="text-align:center;margin-top:18px"><a class="btn btn-green" href="kits/">See all {len(KITS)} kits</a> <a class="btn btn-accent" href="calculators/">Farm calculators</a></p>
  </div>
</section>

<section id="categories">
  <div class="container">
    <h2 class="sec-title">Shop by category</h2>
    <p class="sec-sub">Pick the type of input you need.</p>
    <div class="steps">{cat_tiles}</div>
  </div>
</section>

<section style="background:#fff">
  <div class="container">
    <h2 class="sec-title">Popular products</h2>
    <div class="grid">{''.join(card(p, base) for p in PRODUCTS[:8])}</div>
    <p style="text-align:center;margin-top:26px"><a href="products.html" class="btn btn-green">View all {len(PRODUCTS)} products →</a></p>
  </div>
</section>

<section>
  <div class="container">
    <h2 class="sec-title">Mango flowering season guides</h2>
    <p class="sec-sub">Free, practical steps from our crop team for the weeks before and during flowering.</p>
    <ul class="guide-links">""" + "".join(f'<li><a href="guides/{g["slug"]}/">{e(g["title"])}</a><span>{e(g["desc"])}</span></li>' for g in [x for x in GUIDES if x["crop"] == "mango"][:4]) + f"""</ul>
    <p style="text-align:center;margin-top:18px">""" + " ".join(f'<a class="chip" href="crops/{cid}/">{e(v[0])}</a>' for cid, v in CROPS.items()) + f"""</p>
    <p style="text-align:center;margin-top:14px"><a class="btn btn-green" href="crops/">All crop guides</a> <a class="btn btn-accent" href="dose-calculator/">Dose calculator</a></p>
  </div>
</section>

<section id="how">
  <div class="container">
    <h2 class="sec-title">How to order</h2>
    <div class="steps">
      <div class="step"><div class="n">1</div><b>Choose products</b><p>Pick your pack: 250 ml to 5 L liquids, 500 g to 25 kg solids.</p></div>
      <div class="step"><div class="n">2</div><b>Confirm on WhatsApp</b><p>Send your cart in one tap. We confirm the total with delivery.</p></div>
      <div class="step"><div class="n">3</div><b>Pay</b><p>UPI or card by a secure payment link, or as agreed.</p></div>
      <div class="step"><div class="n">4</div><b>Delivered to your farm</b><p>Sent from our Gujarat plant with tracking details.</p></div>
    </div>
  </div>
</section>"""
ld = jsonld({"@context": "https://schema.org", "@type": "OnlineStore", "name": BRAND, "url": SITE + "/",
             "parentOrganization": ORG, "telephone": STORE.get("phone", "")})
write("index.html", page(f"{BRAND}: biostimulants and biofertilisers, factory-direct",
      f"Buy biostimulants and biofertilisers online, factory-direct from Gujarat Bio Organics (since 2006). Humic acid, seaweed, amino acids, biofertilisers. Pan-India delivery.",
      home, base, "/", ld))

# ---------- all products ----------
chips = '<button class="chip active" onclick="applyFilter(this,\'all\')">All</button>' + "".join(
    f'<a class="chip" href="category/{s}/">{e(n)}</a>' for s, n, _, _ in CATS)
allp = f"""
<section>
  <div class="container">
    <h1 class="sec-title">All products</h1>
    <p class="sec-sub">Liquids in 250 ml, 500 ml, 1 L and 5 L. Solids in 500 g, 1 kg, 2 kg, 4 kg, 8 kg and 25 kg.</p>
    <div class="filters">{chips}</div>
    <div class="grid" id="catalog">{''.join(card(p, base) for p in PRODUCTS)}</div>
  </div>
</section>"""
write("products.html", page(f"All products | {BRAND}",
      f"Shop all {len(PRODUCTS)} biostimulants and biofertilisers factory-direct from Gujarat Bio Organics.",
      allp, base, "/products.html"))

# ---------- cart ----------
write("cart.html", page(f"Your cart | {BRAND}", "Your cart", """
<section><div class="container"><h1 class="sec-title">Your cart</h1><div id="cartbox"></div></div></section>""",
      base, "/cart.html", '<meta name="robots" content="noindex">\n'))

# ---------- policies ----------
pol = open(os.path.join(ROOT, "tools", "policies_body.html"), encoding="utf-8").read()
write("policies.html", page(f"Store policies | {BRAND}", "Shipping, returns, cancellations, privacy and terms.",
      pol, base, "/policies.html"))

# ---------- old product.html links ----------
write("product.html", """<!doctype html><meta charset="utf-8"><title>Redirecting</title>
<script>var id=new URLSearchParams(location.search).get('id');location.replace(id?'product/'+encodeURIComponent(id)+'/':'products.html');</script>
<p><a href="products.html">All products</a></p>""")

# ---------- sitemap + robots ----------

# ---------- shop by crop, stage and problem ----------
import re as _re2, sys as _sys
_sys.path.insert(0, os.path.join(ROOT, "tools"))
from problems import PROBLEMS
STAGES = [("sowing", "Sowing, nursery and planting", r"basal|sowing|seed|sett|nursery|transplant|planting|establish|young"),
          ("growth", "Early growth", r"vegetative|tiller|flush|growth|vigour"),
          ("flowering", "Flowering", r"flower|squaring|panicle|fruit.set|pod.set"),
          ("fruit", "Fruit, grain and pod filling", r"fruit|fill|bulk|bulb|boll|cob|tuber|size|quality|pod|maturity|picking|rhizome"),
          ("after-harvest", "After harvest", r"post-harvest|recovery|ratoon"),
          ("soil", "Soil and whole season", r"soil|root zone|basin|annual|estate|full season|season|programme"),
          ("stress", "Stress recovery", r"stress|cold|rain|heat|drought")]
def _kit_stages(k):
    t = (k["stage"] + " " + k["name"]).lower()
    return [sid for sid, _, rx in STAGES if _re2.search(rx, t)]
def _kit_probs(k):
    t = (k["need"] + " " + k["stage"] + " " + k["name"]).lower()
    return [pid for pid, *_r, krx, _g in PROBLEMS if _re2.search(krx, t)]
def _min_pack(p):
    ps = [(_pv(v)[0], _pv(v)[1], pk) for pk, v in p["packs"].items() if _pv(v)[0] is not None]
    return min(ps) if ps else (None, None, None)
_cat = {"crops": [{"id": c, "name": v[0]} for c, v in sorted(CROPS.items(), key=lambda x: x[1][0])],
        "stages": [{"id": a, "name": b} for a, b, _ in STAGES],
        "problems": [{"id": x[0], "name": x[1]} for x in PROBLEMS],
        "kits": [dict(id=k["id"], sku=k["sku"], name=k["name"], crop=k["crop"], crop_label=k["crop_label"], stage=k["stage"], need=k["need"],
                      price=k["price"], mrp=k.get("mrp"), hero=k["hero"], stages=_kit_stages(k), problems=_kit_probs(k)) for k in KITS],
        "products": []}
for p in PRODUCTS:
    pr, mrp, pk = _min_pack(p)
    _cat["products"].append(dict(id=p["id"], name=p["name"], farmer_title=p["farmer_title"], problems=p["problems"], cat_label=p.get("cat_label", ""),
        form=p["form"], benefits=p.get("benefits", []), crops=p.get("crops", []), packs=list(p["packs"]), price=pr, mrp=mrp, pack=pk,
        kits=sum(1 for k in KITS if any(c["product"] == p["id"] for c in k["components"]))))
write("data/catalog.json", json.dumps(_cat, ensure_ascii=False))

def _sel(id_, label):
    return f'<label>{label}<select id="{id_}"></select></label>'
base = "../"
_probtiles = "".join(f'<li><a href="{base}problems/{x[0]}/">{e(x[1])}</a><span>{e(x[2])}</span></li>' for x in PROBLEMS)
write("shop/index.html", page(f"Shop by crop, stage and problem | {BRAND}", "Find kits and products by your crop, its stage and the problem you see. Best sellers first, with prices.",
  f"""<section><div class="container">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › Shop</nav>
  <h1 class="sec-title">Shop by crop, stage and problem</h1>
  <p class="sec-sub">Pick your crop, then its stage or the problem you see. Kits for your crop come first.</p>
  <div class="calc shopbar">{_sel("f-crop","Crop")}{_sel("f-stage","Stage")}{_sel("f-prob","Problem")}
    <label>Show<select id="f-type"><option value="">Kits and products</option><option value="kit">Kits only</option><option value="product">Products only</option></select></label>
    <label>Price up to (₹)<input id="f-max" type="number" inputmode="numeric" placeholder="any"></label>
    <label>Sort<select id="f-sort"><option value="best">Best sellers first</option><option value="low">Price, low to high</option><option value="high">Price, high to low</option><option value="name">Name</option></select></label></div>
  <p class="muted" id="shop-count"></p>
  <div class="grid" id="shop-out"><p>Loading…</p></div>
  <h2 class="sec-title" style="margin-top:30px">Shop by problem</h2><ul class="guide-links">{_probtiles}</ul>
</div></section>""", base, "/shop/", '<script defer src="../js/shop.js"></script>\n'))

# problem pages
write("problems/index.html", page(f"Shop by problem | {BRAND}", "Start from what you see in your field: weak roots, yellow leaves, flower drop, small fruit, stress and more.",
  f'<section><div class="container article"><nav class="crumbs"><a href="{base}index.html">Home</a> › Shop by problem</nav><h1>What do you see in your field?</h1><p class="lead">Pick the problem. You will see common causes, what to check, our guides and the kits made for that stage.</p><ul class="guide-links">{_probtiles}</ul></div></section>',
  base, "/problems/"))
for pid, name, intro, causes, checks, krx, grx in PROBLEMS:
    base = "../../"
    ks = sorted([k for k in KITS if pid in _kit_probs(k)], key=lambda k: (not k["hero"], k["price"]))[:8]
    ps = [p for p in PRODUCTS if pid in p["problems"]][:6]
    gs = [g for g in GUIDES if _re2.search(grx, g["title"].lower())][:8]
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    body = f"""<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › <a href="{base}problems/">Shop by problem</a> › {e(name)}</nav>
  <h1>{e(name)}</h1><p class="lead">{e(intro)}</p>
  <h2>Common causes</h2><ul class="benefits">{li(causes)}</ul>
  <h2>What to check first</h2><ul class="benefits">{li(checks)}</ul>
  <div class="ask"><b>Not sure what it is?</b><p>Send a few photos and our crop team will look.</p><a class="btn btn-wa" href="{base}crop-help/">Send crop photos</a></div>
  {('<h2>Guides</h2><ul class="guide-links">' + ''.join(f'<li><a href="{base}guides/{g["slug"]}/">{e(g["title"])}</a><span>{e(g["desc"])}</span></li>' for g in gs) + '</ul>') if gs else ''}
  {('<h2>Kits farmers use at this stage</h2><div class="grid">' + ''.join(kit_card(k, base) for k in ks) + '</div><p><a href="' + base + 'shop/?prob=' + pid + '" style="color:var(--green);font-weight:700">See all kits and products for this →</a></p>') if ks else ''}
  {('<h2>Products</h2><div class="grid">' + ''.join(card(p, base) for p in ps) + '</div>') if ps else ''}
  <div class="note">Results vary by farm, soil and season. Our products support crop nutrition and soil biology as each label states. They are not pesticides and are not a cure for any pest or disease.</div>
</div></section>"""
    write(f"problems/{pid}/index.html", page(f"{name}: causes, checks and kits | {BRAND}", intro, body, base, f"/problems/{pid}/"))

# compare and large farm quote
base = "../"
write("compare/index.html", page(f"Compare products | {BRAND}", "Compare up to three products side by side, with uses, packs and price per litre or kilo.",
  f"""<section><div class="container article"><nav class="crumbs"><a href="{base}index.html">Home</a> › Compare</nav>
  <h1>Compare products</h1><p class="lead">Pick up to three products to see them side by side.</p>
  <div class="calc">{_sel("cmp-1","Product 1")}{_sel("cmp-2","Product 2")}{_sel("cmp-3","Product 3")}</div>
  <div id="cmp-out" style="margin-top:16px"></div></div></section>""", base, "/compare/", '<script defer src="../js/compare.js"></script>\n'))
write("bulk-quote/index.html", page(f"Large farm quote | {BRAND}", "Farms of 10 acres or more, estates and FPOs: ask for a season quote on WhatsApp.",
  f"""<section><div class="container article"><nav class="crumbs"><a href="{base}index.html">Home</a> › Large farm quote</nav>
  <h1>Large farm quote</h1><p class="lead">For farms of 10 acres or more, estates and FPOs. Tell us your crops and acres and our team will send a season quote on WhatsApp.</p>
  <div class="calc">
    <label>Your name<input id="bq-name"></label>
    <label>Farm, estate or FPO name<input id="bq-org"></label>
    <label>Village and district<input id="bq-place"></label>
    <label>Crops and acres<textarea id="bq-crops" rows="3" placeholder="for example cotton 40 acres, groundnut 25 acres"></textarea></label>
    <label>When you need the first delivery<input id="bq-when" placeholder="for example before sowing in June"></label>
    <button class="btn btn-wa" type="button" onclick="khBulk()">Ask for a quote on WhatsApp</button>
  </div>
  <p>Dealers, distributors and export buyers can also visit <a href="https://b2b.gujaratbio.com">our B2B site</a>.</p>
</div></section>
<script>function khBulk(){{const v=id=>document.getElementById(id).value.trim();
const t="Namaste 🙏 Large farm quote\\nName: "+v("bq-name")+"\\nFarm/FPO: "+v("bq-org")+"\\nVillage and district: "+v("bq-place")+"\\nCrops and acres: "+v("bq-crops")+"\\nFirst delivery: "+v("bq-when");
window.open("https://wa.me/{WA}?text="+encodeURIComponent(t),"_blank");}}</script>""", base, "/bulk-quote/"))

# ---------- Hindi and Gujarati words for menus, buttons, crops and kits (tools/i18n/*.tsv) ----------
def _tsv(name):
    out = {}
    fp = os.path.join(ROOT, "tools", "i18n", name)
    for line in open(fp, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) == 3 and parts[0]: out[parts[0]] = {"hi": parts[1], "gu": parts[2]}
    return out
_LMAP, _LCROPS = {}, []
for f_ in ("ui.tsv", "stages.tsv", "kits.tsv", "crops.tsv"):
    m_ = _tsv(f_); _LMAP.update(m_)
    if f_ == "crops.tsv": _LCROPS = list(m_)
write("data/lang.json", json.dumps({"_readme": "Built from tools/i18n/*.tsv by build_site.py. Edit the tsv files, not this file.", "map": _LMAP, "crops": _LCROPS}, ensure_ascii=False))

# ---------- farmer reviews: only entries with "consent": true are published ----------
_rv_path = os.path.join(ROOT, "data", "reviews_source.json")
_rv = json.load(open(_rv_path, encoding="utf-8")).get("reviews", []) if os.path.exists(_rv_path) else []
write("data/reviews.json", json.dumps({"reviews": [r for r in _rv if r.get("consent") is True]}, ensure_ascii=False))

# ---------- crop photo help, review form, my list ----------
_crop_opts = "".join(f'<option value="{e(v[0])}" data-id="{c}">{e(v[0])}</option>' for c, v in sorted(CROPS.items(), key=lambda x: x[1][0]))
base = "../"
write("crop-help/index.html", page(f"Crop photo help | {BRAND}", "Send photos of your crop on WhatsApp and our crop team will look at the problem with you.",
  f"""<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › Crop photo help</nav>
  <h1>Crop photo help</h1>
  <p class="lead">Fill in a few details, then send your photos on WhatsApp. Our crop team will look at them and reply.</p>
  <div class="calc">
    <label>Crop<select id="ch-crop">{_crop_opts}</select></label>
    <label>Stage<select id="ch-stage"><option>Nursery or sowing</option><option>Early growth</option><option>Flowering</option><option>Fruit, pod or grain filling</option><option>Near harvest</option><option>After harvest</option></select></label>
    <label>Problem<select id="ch-prob"><option>Yellow or pale leaves</option><option>Spots on leaves or fruit</option><option>Leaves curling or drying</option><option>Insects or pests seen</option><option>Flowers or fruit dropping</option><option>Slow or weak growth</option><option>Roots rotting or plant wilting</option><option>Something else</option></select></label>
    <label>What you see, in your words<textarea id="ch-text" rows="3" placeholder="for example lower leaves turning yellow for one week"></textarea></label>
    <label>Your village and district<input id="ch-place" placeholder="for example Mahuva, Bhavnagar"></label>
    <label>Acres<input id="ch-acres" type="number" inputmode="decimal" step="any"></label>
    <button class="btn btn-wa" type="button" onclick="khCropHelp()">Send photos on WhatsApp</button>
  </div>
  <h2>Photos that help us most</h2>
  <ul class="benefits"><li>The whole plant, from a little distance</li><li>A close photo of the problem, on both sides of a leaf</li><li>The roots, if the plant is wilting</li><li>A wide photo of the field</li></ul>
  <p class="note">WhatsApp opens with your details typed in. Attach your photos there before you press send. Our team may suggest a product, but the dose always comes from its label.</p>
</div></section>
<script>
function khCropHelp(){{const v=id=>document.getElementById(id).value.trim();
 const t="Namaste 🙏 Crop photo help\\nCrop: "+v("ch-crop")+"\\nStage: "+v("ch-stage")+"\\nProblem: "+v("ch-prob")+(v("ch-text")?"\\nWhat I see: "+v("ch-text"):"")+(v("ch-place")?"\\nVillage and district: "+v("ch-place"):"")+(v("ch-acres")?"\\nAcres: "+v("ch-acres"):"")+"\\n\\nI am sending photos now.";
 window.open("https://wa.me/{WA}?text="+encodeURIComponent(t),"_blank");}}
document.addEventListener("DOMContentLoaded",()=>{{const c=new URLSearchParams(location.search).get("crop");if(!c)return;const o=[...document.querySelectorAll("#ch-crop option")].find(x=>x.dataset.id===c);if(o)o.selected=true;}});
</script>""", base, "/crop-help/"))

write("review/index.html", page(f"Write a review | {BRAND}", "Tell other farmers what you saw after using a Kisan Haat product or kit.",
  f"""<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › Write a review</nav>
  <h1>Write a review</h1>
  <p class="lead">Tell other farmers what you saw on your own farm. Your review reaches our team on WhatsApp, and we add it to the site only if you agree below.</p>
  <div class="calc">
    <label>Product or kit<input id="rv-item" readonly></label>
    <label>Your name<input id="rv-name"></label>
    <label>Your village and district<input id="rv-place" placeholder="for example Mahuva, Bhavnagar"></label>
    <label>Crop<select id="rv-crop"><option value="">Choose your crop</option>{_crop_opts}</select></label>
    <label>What you saw, in your words<textarea id="rv-text" rows="4"></textarea></label>
    <label style="display:flex;gap:8px;align-items:flex-start;font-weight:500"><input type="checkbox" id="rv-ok" style="width:auto;margin-top:4px"> I agree that Kisan Haat may show my name, village, crop and these words on its website.</label>
    <button class="btn btn-wa" type="button" onclick="khReview()">Send review on WhatsApp</button>
  </div>
  <p class="note">Write only what you saw yourself. Results vary by farm, soil and season, and every review is shown as one farmer's own experience.</p>
</div></section>
<script>
const RQ=new URLSearchParams(location.search);document.addEventListener("DOMContentLoaded",()=>{{document.getElementById("rv-item").value=RQ.get("name")||"";}});
function khReview(){{const v=id=>document.getElementById(id).value.trim();
 if(!v("rv-text")){{document.getElementById("rv-text").focus();document.getElementById("rv-text").placeholder="Please write what you saw";return;}}
 const ok=document.getElementById("rv-ok").checked;
 const t="Namaste 🙏 My review for Kisan Haat\\nItem: "+v("rv-item")+" ("+(RQ.get("item")||"")+")\\nName: "+v("rv-name")+"\\nVillage and district: "+v("rv-place")+"\\nCrop: "+v("rv-crop")+"\\nWhat I saw: "+v("rv-text")+"\\nShow on website: "+(ok?"Yes, I agree":"No, only for your team");
 window.open("https://wa.me/{WA}?text="+encodeURIComponent(t),"_blank");}}
</script>""", base, "/review/"))

write("my-list/index.html", page(f"My list | {BRAND}", "Your saved products and kits, what you viewed recently, and your past orders to reorder.",
  f"""<section><div class="container article">
  <nav class="crumbs"><a href="{base}index.html">Home</a> › My list</nav>
  <h1>My list</h1>
  <p class="lead">Kept on this phone only. Nothing here is sent to us until you order.</p>
  <div id="mylist"><p>Loading…</p></div>
</div></section>""", base, "/my-list/"))

# ---------- install as an app ----------
write("manifest.webmanifest", json.dumps({"name": f"{BRAND} by Gujarat Bio Organics", "short_name": BRAND, "start_url": "./index.html", "scope": "./",
  "display": "standalone", "background_color": "#f7f6f1", "theme_color": "#1d5c2f", "lang": "en",
  "icons": [{"src": "assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}, ensure_ascii=False, indent=1))

urls = ["/", "/products.html", "/policies.html", "/about/", "/dose-calculator/", "/crops/", "/calculators/", "/faq/", "/crop-help/", "/review/", "/shop/", "/problems/", "/compare/", "/bulk-quote/"] + [f"/problems/{x[0]}/" for x in PROBLEMS] + [f"/{p}/" for p, t, d, i_, f_ in TOOLS if f_] + [f"/crops/{c}/" for c in CROPS] + [f"/guides/{g['slug']}/" for g in GUIDES] + ["/kits/"] + [f"/kits/{k['id']}/" for k in KITS] + (["/videos/"] if VIDEOS else []) + (["/stories/"] if STORIES else []) + LANG_URLS + [f"/category/{s}/" for s, *_ in CATS] + [f"/product/{p['id']}/" for p in PRODUCTS]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nDisallow: /cart.html\nDisallow: /tools/*.py\nDisallow: /tools/policies_body.html\nDisallow: /content/\nSitemap: {SITE}/sitemap.xml\n")
print(f"Built {len(PRODUCTS)} products, {len(CATS)} categories, {len(GUIDES)} guides, {len(KITS)} kits, {len(VIDEOS)} videos, {len(STORIES)} stories, {len(urls)} sitemap URLs")

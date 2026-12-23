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
COMBOS = [c for c in _load("combos.json", "combos") if c.get("items")]
VIDEOS = _load("videos.json", "videos")
STORIES = [x for x in _load("stories.json", "stories") if x.get("consent") is True]
SITECFG = json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "data", "site.json")) else {}

def content(rel, base):
    t = open(os.path.join(ROOT, "content", rel), encoding="utf-8").read()
    return t.replace("{{base}}", base)

# Farmer store shows only products marked good for farmers; formulator grades stay on the B2B site.
PRODUCTS = [p for p in DATA["products"] if p.get("d2c_fit") != "Formulator / B2B only"]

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
{track_head()}{extra_head}</head>
<body data-base="{base}" data-pid="{e(pid)}">

<header>
  <div class="topbar">Pan-India delivery · Factory-direct from Gujarat Bio Organics · Since 2006</div>
  <div class="nav">
    <a href="{base}index.html" class="brand">{e(BRAND)}<small>by Gujarat Bio Organics Pvt. Ltd.</small></a>
    <nav class="nav-links">
      <a href="{base}products.html">Shop</a>
      <a href="{base}crops/">Crop guides</a>
      <a href="{base}dose-calculator/">Dose calculator</a>
      <a href="{base}about/">About</a>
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
      </div>
    </div>
    <div class="fine">© Gujarat Bio Organics Pvt. Ltd. Results depend on crop, soil and season. Farmer experiences on this site are individual reports, not guarantees. Always follow label directions.</div>
  </div>
</footer>

<a class="wa-float" href="https://wa.me/{WA}?text=Namaste%20%F0%9F%99%8F" aria-label="WhatsApp">💬</a>
<script src="{base}js/store.js"></script>
</body>
</html>
"""

def card(p, base):
    img = (f'<img src="{base}{e(p["image"])}" alt="{e(p["name"])}" loading="lazy">'
           if p.get("image") else p.get("icon", ""))
    _, cname = cat_of(p)
    return f"""<div class="card" data-cat="{p['category']}" data-form="{p['form']}">
      <a href="{base}product/{p['id']}/"><div class="thumb">{img}</div></a>
      <div class="body">
        <span class="tag">{e(cname or '')} · {e(p['form'])}</span>
        <h3><a href="{base}product/{p['id']}/">{e(p['name'])}</a></h3>
        <div class="from" data-from="{p['id']}"><b>Price on WhatsApp</b></div>
        <a class="btn btn-green" href="{base}product/{p['id']}/">View and buy</a>
      </div>
    </div>"""

def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>\n"

ORG = {"@type": "Organization", "name": "Gujarat Bio Organics Pvt. Ltd.", "url": "https://gujaratbio.com"}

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
    </div>
  </div>
  {('<h2 class="sec-title" style="margin-top:20px">More in ' + e(cname) + '</h2><div class="grid">' + ''.join(card(q, base) for q in related) + '</div>') if related else ''}
</div>"""
    ld = jsonld({"@context": "https://schema.org", "@type": "Product", "name": p["name"],
                 "description": p.get("desc", ""), "category": cname,
                 "brand": {"@type": "Brand", "name": "Gujarat Bio Organics"}, "manufacturer": ORG,
                 "url": f"{SITE}/product/{p['id']}/"})
    ld += jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": cname, "item": f"{SITE}/category/{slug}/"},
        {"@type": "ListItem", "position": 3, "name": p["name"]}]})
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
</div></section>"""
    write(f"crops/{crop}/index.html", page(f"{ctitle} | {BRAND}", cdesc, html_, base, f"/crops/{crop}/",
          hreflang(f"/crops/{crop}/") + jsonld({"@context": "https://schema.org", "@type": "CollectionPage", "name": ctitle, "description": cdesc,
                  "hasPart": [{"@type": "Article", "headline": g["title"], "url": f"{SITE}/guides/{g['slug']}/"} for g in GUIDES if g["crop"] == crop]})))

# crop guides index
base = "../"
tiles = "".join(f'<li><a href="{base}crops/{cid}/">{e(cname)}</a><span>{e(cdesc)}</span></li>' for cid, (cname, _t, cdesc) in CROPS.items())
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
  <a class="btn btn-wa" href="https://wa.me/{WA}?text={e('Namaste 🙏 I read: ' + g['title'])}">Ask on WhatsApp</a></div>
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

# ---------- kits (only when data/combos.json has kits) ----------
for k in COMBOS:
    base = "../../"
    byid = {p["id"]: p for p in PRODUCTS}
    rows = "".join(f'<li>{e(byid[i["product"]]["name"]) if i["product"] in byid else e(i["product"])} · {e(i["pack"])} × {int(i.get("qty",1))}</li>' for i in k["items"])
    write(f"kits/{k['id']}/index.html", page(f"{k['name']} | {BRAND}", k.get("desc", k["name"]),
          f'<section><div class="container article"><nav class="crumbs"><a href="{base}index.html">Home</a> › Kits › {e(k["name"])}</nav><h1>{e(k["name"])}</h1><p>{e(k.get("desc",""))}</p><ul class="benefits">{rows}</ul><div id="kitbox" data-kit="{e(k["id"])}"></div></div></section>',
          base, f"/kits/{k['id']}/"))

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
    <a href="products.html" class="btn btn-accent">Shop all products</a>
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
urls = ["/", "/products.html", "/policies.html", "/about/", "/dose-calculator/", "/crops/"] + [f"/crops/{c}/" for c in CROPS] + [f"/guides/{g['slug']}/" for g in GUIDES] + [f"/kits/{k['id']}/" for k in COMBOS] + (["/videos/"] if VIDEOS else []) + (["/stories/"] if STORIES else []) + LANG_URLS + [f"/category/{s}/" for s, *_ in CATS] + [f"/product/{p['id']}/" for p in PRODUCTS]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nDisallow: /cart.html\nDisallow: /tools/*.py\nDisallow: /tools/policies_body.html\nDisallow: /content/\nSitemap: {SITE}/sitemap.xml\n")
print(f"Built {len(PRODUCTS)} products, {len(CATS)} categories, {len(GUIDES)} guides, {len(COMBOS)} kits, {len(VIDEOS)} videos, {len(STORIES)} stories, {len(urls)} sitemap URLs")

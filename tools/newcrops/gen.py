"""Writes content/crops/<id>.html and content/guides/<slug>.html for crops defined in tools/newcrops/*.py,
and adds them to data/crops.json and data/guides.json. Re-runnable."""
import json, os, glob, importlib.util
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOTE = ('<div class="note">These are general practices. Your variety, soil, season and region change what is right. '
        'Send a photo or your plan on WhatsApp and our team will suggest what fits.</div>')
def blocks(items):
    out = []
    for it in items:
        if isinstance(it, tuple) and it[0] == "ul":
            out.append('<ul>' + "".join(f"<li>{x}</li>" for x in it[1]) + '</ul>')
        elif isinstance(it, tuple) and it[0] == "ol":
            out.append('<ol class="steps-list">' + "".join(f"<li>{x}</li>" for x in it[1]) + '</ol>')
        elif isinstance(it, tuple) and it[0] == "h":
            out.append(f"<h2>{it[1]}</h2>")
        elif it:
            out.append(f"<p>{it}</p>")
    return "\n".join(out)
crops = json.load(open(f"{ROOT}/data/crops.json", encoding="utf-8"))
guides = json.load(open(f"{ROOT}/data/guides.json", encoding="utf-8"))
have_c = {c["id"]: c for c in crops["crops"]}; have_g = {g["slug"]: g for g in guides["guides"]}
for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "c_*.py"))):
    spec = importlib.util.spec_from_file_location("m", f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for C in m.CROPS:
        body = f'<p class="lead">{C["lead"]}</p>\n<h2>The {C["name"].lower()} crop at a glance</h2>\n'
        if C.get("tnote"): body += f'<p>{C["tnote"]}</p>\n'
        body += '<ul class="timeline">' + "".join((f"<li><b>{a}:</b> {b}</li>" if b else f"<li><b>{a}</b></li>") for a, b in C["timeline"]) + "</ul>\n"
        for st, head in C["sections"]:
            body += f'<h2>{head}</h2>\n<ul class="guide-links">{{{{links:{st}}}}}</ul>\n'
        open(f"{ROOT}/content/crops/{C['id']}.html", "w", encoding="utf-8").write(body)
        entry = {"id": C["id"], "name": C["name"], "title": C["title"], "desc": C["desc"]}
        if C["id"] in have_c: have_c[C["id"]].update(entry)
        else: crops["crops"].append(entry); have_c[C["id"]] = entry
        for G in C["guides"]:
            html = f'<p class="lead">{G["lead"]}</p>\n' + blocks(G["body"]) + "\n" + (G.get("note") or NOTE)
            open(f"{ROOT}/content/guides/{G['slug']}.html", "w", encoding="utf-8").write(html)
            ge = {"slug": G["slug"], "crop": C["id"], "title": G["title"], "desc": G["desc"], "stage": G["stage"], "date": "2026-12-23"}
            if G["slug"] in have_g: have_g[G["slug"]].update(ge)
            else: guides["guides"].append(ge); have_g[G["slug"]] = ge
json.dump(crops, open(f"{ROOT}/data/crops.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(guides, open(f"{ROOT}/data/guides.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(crops["crops"]), "crops", len(guides["guides"]), "guides")

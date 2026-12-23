"""Import the GBO master combo catalogue CSV into the public store data.

Usage: python3 tools/import_catalogue.py /path/to/gbo-master-combo-catalogue.csv

Only farmer-facing fields are written. Cost price, margin, competitor notes,
source URLs, GST/FCO checks, internal flags and dose notes are NOT copied,
because everything under data/ is public on the website.
Keep the CSV itself out of this repo.
"""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMP = {
 "Humic and Fulvic Acid 25.05% Liquid": "humic-and-fulvic-acid-25-05-liquid",
 "Ascophyllum nodosum 7% Liquid": "ascophyllum-nodosum-7-liquid",
 "Kappaphycus alvarezii 9.5% Liquid": "kappaphycus-alvarezii-9-5-liquid",
 "Protein Hydrolysates 25% (Plant Source) Liquid": "protein-hydrolysate-plant-source-25-liquid-granule-or-powder",
 "Protein hydrolysate (Amino acids 10%) (Plant Source) Liquid": "amino-acid-10-liquid-granule-or-powder",
 "Humic and Fulvic Acid 76% Powder": "humic-and-fulvic-acid-76-powder",
 "Humic Acid 51% Granular": "humic-acid-51-granular",
 "Mycorrhizal Biofertilisers": "mycorrhizal-biofertilisers-liquid-or-carrier-powder",
 "PSB": "phosphate-solubilising-bacteria-liquid-or-carrier-powder",
 "KMB": "potash-mobilising-bacteria-kmb-liquid-or-carrier-powder",
 "Azotobacter": "azotobacter-liquid-or-carrier-powder",
 "Azospirillum": "azospirillum-liquid-or-carrier-powder",
 "Acetobacter": "acetobacter-liquid-or-carrier-powder",
 "Zinc Solubilising Bacteria": "zinc-solubilising-bacteria-liquid-or-carrier-powder",
 "Mixture of seaweed extract and algal extract Liquid": "seaweed-algal-extract-liquid",
 "Kappaphycus alvarezii and Sargassum swartzii 1:1 Liquid": "kappaphycus-alvarezii-sargassum-swartzii-1-1-liquid",
 "Protein hydrolysate 27% (Plant Source) Powder": "protein-hydrolysate-plant-source-27-liquid-granule-or-powder",
 "Mixture of Humic acid and Seaweed extract Granules": "humic-acid-seaweed-extract-granules",
 "Humic Acid 5% Powder": "humic-acid-5-powder",
 "Immunity Mango Special": None, "Immunity Gold": None,
}
CROP = {
 "Mango": "mango", "Potato": "potato", "Cotton": "cotton", "Chilli": "chilli", "Sugarcane": "sugarcane", "Onion": "onion",
 "Cumin": "cumin", "Citrus": "citrus", "Banana": "banana", "Pomegranate": "pomegranate", "Grapes": "grapes", "Paddy": "paddy",
 "Papaya": "papaya", "Guava": "guava", "Apple (Later Wave)": "apple", "Strawberry": "strawberry", "Tomato": "tomato",
 "Maize": "maize", "Wheat": "wheat", "Coconut": "coconut", "Tea": "tea", "Brinjal": "brinjal", "Okra (Bhindi)": "okra",
 "Cauliflower & Cabbage": "cauliflower-cabbage", "Cucurbits (Cucumber/Gourd)": "cucurbits", "Watermelon & Muskmelon": "melons",
 "Bajra (Pearl Millet)": "bajra", "Jowar (Sorghum)": "jowar", "Ragi (Finger Millet)": "ragi", "Barley": "barley",
 "Marigold & Floriculture": "floriculture", "Leafy Vegetables": "leafy-vegetables", "Fodder Crops": "fodder", "Soybean": "soybean",
 "Peas & Beans": "peas-beans", "Garlic": "garlic", "Turmeric": "turmeric", "Ginger": "ginger", "Areca Nut": "arecanut",
 "Betel Vine": "betel-vine", "Castor": "castor", "Chana (Gram)": "chana", "Groundnut": "groundnut", "Mustard": "mustard",
 "Sesame (Til)": "sesame", "Tobacco": "tobacco", "Tur / Moong / Urad Pulses": "pulses", "Multi-crop": "all",
}

def slug(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")

FIX = [
    (r"\s*\(Later Wave\)", ""), (r"\s*-\s*Single Hero\b", ""), (r"\s*\(Split Dispatch\)", " (Sent in Parts)"),
    (r";?\s*gentle on leaves/flowers/fruit per owner note[^,;]*", ""), (r",?\s*split dispatch for expiry/cash-flow", ", sent in parts through the season"),
    (r"in 2-3 dispatches", "sent in 2 to 3 parts"), (r",?\s*split dispatch\b", ", sent in parts"), (r",\s*2-3 dispatches", ", sent in 2 to 3 parts"),
    (r"^(\d+) units split$", r"\1 units, sent in parts"), (r"10-acre planning, split", "10-acre pack, sent in parts"),
    (r"confirm crop suitability", "ask us if it suits your crop"),
    (r"Flower(/fruit)? drop worry,?( weak set)?\s*\(nutrition( support)? only\)", "Nutrition support for flowering and setting"),
    (r"\s*\((no cure claim|no aroma guarantee|no grade guarantee)\)", ""), (r"\s*\(Label Check\)", ""), (r"\s*\(Split\)", " (Sent in Parts)"),
    (r"\bsubject to label\b", "as the label allows"), (r"\bONLY if label permits\b", "where the label allows"),
    (r"\s*\(certifier approval needed\)", ", check with your organic certifier first"), (r"\*$", ""), (r"^Single-component hero vs all-in-one tonic bottles$", "Single product"),
]
def tidy(s):
    s = s.strip()
    for a, b in FIX: s = re.sub(a, b, s, flags=re.I)
    return s.strip()
def clean_need(s):
    return tidy(re.sub(r"^(Premium|Farmer Combo|Starter|Value|Basic|Economy)\s*-\s*", "", s.strip()))

def clean_pack(s):
    if s.lower().startswith("1 retail unit/component"):
        return "1 L or 1 kg of each product"
    return s.strip()

def num(s):
    s = (s or "").replace(",", "").strip()
    try: return int(float(s))
    except ValueError: return None

def main(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    kits, singles, seen = [], {}, set()
    for r in rows:
        price = num(r["Online_Price_INR"])
        b2b = r["Crop_Group"] == "B2B" or "quote" in r["Channel"].lower()
        if b2b or price is None:
            continue
        crop = CROP.get(r["Crop"].strip())
        if crop is None:
            print("unmapped crop:", r["Crop"]); continue
        comps = [c.strip() for c in r["Components"].split("+")]
        for c in comps:
            if c not in COMP: print("unmapped component:", c)
        name = tidy(r["Combo_Name"])
        s = slug(name)
        if s in seen: s = f"{s}-{r['SKU'].lower()}"
        seen.add(s)
        mrp = num(r["MRP_INR"])
        kit = {
            "sku": r["SKU"].strip(), "id": s, "name": name,
            "crop": crop, "crop_label": r["Crop"].replace(" (Later Wave)", "").strip(), "group": r["Crop_Group"].strip(),
            "stage": tidy(r["Stage"]), "need": clean_need(r["Problem_or_Need"]),
            "components": [{"name": c, "product": COMP.get(c)} for c in comps],
            "pack": tidy(clean_pack(r["Pack_Size"])), "price": price,
            "mrp": mrp if mrp and mrp > price else None,
            "hero": r["Hero_Priority"].startswith("P1"), "single": r["SKU"].startswith("SGL"),
        }
        kits.append(kit)
        if kit["single"] and len(comps) == 1 and COMP.get(comps[0]):
            singles[COMP[comps[0]]] = (r["Pack_Size"].strip(), price, kit["mrp"])
    out = {"_readme": "Generated by tools/import_catalogue.py from the owner's combo catalogue. Public fields only. Prices are online prices incl. taxes; mrp is the struck-through price.",
           "kits": kits}
    json.dump(out, open(os.path.join(ROOT, "data", "kits.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # single-product prices
    pj = os.path.join(ROOT, "data", "products.json")
    db = json.load(open(pj, encoding="utf-8"))
    n = 0
    for p in db["products"]:
        if p["id"] in singles:
            pack, price, mrp = singles[p["id"]]
            if pack not in p["packs"]:
                p["packs"] = {pack: None, **p["packs"]}
            p["packs"][pack] = {"price": price, "mrp": mrp} if mrp else price
            if p.get("d2c_fit", "").startswith("Formulator"):
                p["d2c_fit"] = "Good for farmers"
            n += 1
    json.dump(db, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(kits)} kits, {sum(k['hero'] for k in kits)} heroes, {n} single products priced")

if __name__ == "__main__":
    main(sys.argv[1])

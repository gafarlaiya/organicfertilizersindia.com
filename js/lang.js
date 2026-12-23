/* Kisan Haat: Hindi and Gujarati for menus, buttons, crops, kit names and calculators.
   Words live in data/lang.json (built from tools/i18n/*.tsv). Long guide text stays in English
   unless the page has its own gu/ or hi/ version, which the switch opens instead. */
(function () {
  const B = (document.body && document.body.dataset.base) || "";
  const KEY = "kh_lang", NAMES = { en: "EN", hi: "हिं", gu: "ગુ" };
  let D = null, L = "en";
  try { L = localStorage.getItem(KEY) || "en"; } catch (e) {}
  if (!/^(en|hi|gu)$/.test(L)) L = "en";
  const pageLang = document.documentElement.lang || "en";

  function look(t) {
    const m = D.map[t];
    return m ? m[L] : null;
  }
  function tr(t) {
    if (!t) return null;
    let r = look(t); if (r) return r;
    let m;
    if ((m = t.match(/^› (.+)$/)) && (r = tr(m[1]))) return "› " + r;
    if ((m = t.match(/^· (.+)$/)) && (r = tr(m[1]))) return "· " + r;
    if (t.includes(" · ")) {
      const parts = t.split(" · "), out = parts.map(p => tr(p) || p);
      if (out.some((o, i) => o !== parts[i])) return out.join(" · ");
    }
    if ((m = t.match(/^for example (.+)$/))) return { hi: "जैसे " + m[1], gu: "દા.ત. " + m[1] }[L];
    if ((m = t.match(/^(\d+)% off$/))) return m[1] + "% " + (look("off") || "off");
    if ((m = t.match(/^See all (\d+) kits$/))) return { hi: `सभी ${m[1]} किट देखें`, gu: `બધી ${m[1]} કિટ જુઓ` }[L];
    if ((m = t.match(/^View all (\d+) products →$/))) return { hi: `सभी ${m[1]} उत्पाद देखें →`, gu: `બધી ${m[1]} પ્રોડક્ટ જુઓ →` }[L];
    if ((m = t.match(/^(More kits for|Kits for) (.+)$/))) {
      const c = tr(m[2].replace(/^./, x => x.toUpperCase())) || tr(m[2]) || m[2];
      return m[1] === "Kits for" ? { hi: `किट: ${c}`, gu: `કિટ: ${c}` }[L] : { hi: `और किट: ${c}`, gu: `વધુ કિટ: ${c}` }[L];
    }
    if ((m = t.match(/^More in (.+)$/))) { const c = tr(m[1]) || m[1]; return { hi: `${c} में और`, gu: `${c}માં વધુ` }[L]; }
    if ((m = t.match(/^From (₹[\d,]+)$/))) return { hi: `${m[1]} से`, gu: `${m[1]}થી` }[L];
    // kit names: "<crop label> <kit type>"
    for (const c of D.cropLabels) {
      if (t.startsWith(c + " ")) {
        const rest = t.slice(c.length + 1), a = look(c), b = look(rest);
        if (a && b) return b + " (" + a + ")";
      }
    }
    return null;
  }

  const SKIP = new Set(["SCRIPT", "STYLE", "TEXTAREA", "CODE"]);
  function walk(root) {
    if (L === "en" || !D) return;
    const it = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: n => (n.parentNode && !SKIP.has(n.parentNode.nodeName) && !(n.parentNode.closest && n.parentNode.closest("[data-no-tr]")) && n.nodeValue.trim()) ? 1 : 2
    });
    const nodes = []; while (it.nextNode()) nodes.push(it.currentNode);
    nodes.forEach(n => {
      const raw = n.nodeValue, t = raw.replace(/\s+/g, " ").trim();
      if (t.length > 90) return;
      const r = tr(t);
      if (r && r !== t) { n._en = n._en || raw; n.nodeValue = raw.replace(raw.trim(), r); }
    });
    root.querySelectorAll && root.querySelectorAll("[placeholder]").forEach(el => {
      const r = tr(el.getAttribute("placeholder")); if (r) el.setAttribute("placeholder", r);
    });
  }

  function altHref(lang) {
    const l = document.querySelector(`link[rel="alternate"][hreflang="${lang}"]`);
    return l ? l.getAttribute("href") : null;
  }
  function setLang(lang) {
    try { localStorage.setItem(KEY, lang); } catch (e) {}
    const alt = altHref(lang === "en" ? "en" : lang) || (lang === "en" ? altHref("x-default") : null);
    if (alt && lang !== pageLang) { location.href = alt.replace(/^https?:\/\/[^/]+\//, B); return; }
    location.reload();
  }
  window.khSetLang = setLang;

  function picker() {
    const nav = document.querySelector(".nav-links");
    if (!nav || document.getElementById("langpick")) return;
    const cur = pageLang !== "en" ? pageLang : L;
    const box = document.createElement("span");
    box.id = "langpick"; box.className = "langpick"; box.setAttribute("data-no-tr", "");
    box.innerHTML = Object.keys(NAMES).map(k => `<button type="button" class="${k === cur ? "on" : ""}" onclick="khSetLang('${k}')" aria-label="${k}">${NAMES[k]}</button>`).join("");
    nav.appendChild(box);
  }

  async function start() {
    picker();
    if (L === "en" || pageLang !== "en") return;
    try { D = await fetch(B + "data/lang.json").then(r => r.json()); } catch (e) { return; }
    D.cropLabels = Object.keys(D.map).filter(k => D.crops.includes(k)).sort((a, b) => b.length - a.length);
    document.documentElement.lang = L;
    walk(document.body);
    new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => {
      if (n.nodeType === 1) walk(n); else if (n.nodeType === 3 && n.parentNode) walk(n.parentNode);
    }))).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();

/* Kisan Haat service worker: lets the site install as an app and open recent pages with weak signal.
   Network first, saved copy when offline. Prices always come fresh when there is a connection. */
const C = "kh-v1";
const SHELL = ["./", "./index.html", "./css/style.css", "./js/store.js", "./js/tools.js", "./js/extras.js", "./js/lang.js", "./cart.html", "./my-list/index.html"];
self.addEventListener("install", e => e.waitUntil(caches.open(C).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET" || new URL(r.url).origin !== location.origin) return;
  e.respondWith(fetch(r).then(res => { const copy = res.clone(); caches.open(C).then(c => c.put(r, copy)); return res; })
    .catch(() => caches.match(r).then(m => m || caches.match("./index.html"))));
});

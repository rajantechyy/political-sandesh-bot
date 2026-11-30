// पॉलिटिकल संदेश: ऑफलाइन के लिए ऐप को फोन में सहेजना
const CACHE = "ps-v3";
const SHELL = ["./", "index.html", "manifest.json", "icon-192.png", "icon-512.png", "users.js"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET") return;
  // खबरें: पहले इंटरनेट से, न मिले तो सहेजी हुई
  if (url.pathname.endsWith("seen.json")) {
    e.respondWith(fetch(e.request).then(r => {
      const copy = r.clone(); caches.open(CACHE).then(c => c.put("news-cache", copy)); return r;
    }).catch(() => caches.match("news-cache")));
    return;
  }
  // ऐप की फाइलें: पहले इंटरनेट से (ताकि बदलाव तुरंत दिखे), न मिले तो सहेजी हुई
  if (url.origin === location.origin) {
    e.respondWith(fetch(e.request).then(r => {
      const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r;
    }).catch(() => caches.match(e.request, { ignoreSearch: true })));
  }
});

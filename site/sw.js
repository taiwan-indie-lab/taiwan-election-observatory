// 離線快取：網頁本體「先連網、失敗才用快取」（每日更新能立刻看到）；
// 帶 ?v= 版本號的 js/css 與圖示「先用快取」（版本號變了就是新檔）。
const CACHE = "tw-election-v3";
const SHELL = ["./", "index.html", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  if (req.headers.has("range") || /\/(media|opendata)\//.test(new URL(req.url).pathname)) return;  // 影片分段請求、CSV 下載交給瀏覽器
  const url = new URL(req.url);
  const versioned = url.searchParams.has("v") || url.pathname.includes("/icons/");
  if (versioned) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok) {
        const copy = res.clone();
        // 每天建置都會換版本號：存新版時順便刪掉同一檔案的舊版本，避免快取無限累積（data.js 每版約 180 KB）
        caches.open(CACHE).then(c => c.keys().then(ks => Promise.all(ks.filter(k => { const u = new URL(k.url); return u.pathname === url.pathname && u.search !== url.search; }).map(k => c.delete(k)))).then(() => c.put(req, copy)));
      }
      return res;
    })));
  } else {
    e.respondWith(fetch(req).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req).then(hit => hit || caches.match("index.html"))));
  }
});

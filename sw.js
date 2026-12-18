/* 创游世界游戏库 · Service Worker
 * 策略：页面/HTML 走「网络优先，离线回退缓存」；其余静态资源「缓存优先」。
 * 页面更新无需改版本号：联网时总会先取到最新的 index.html / lib.html 并刷新缓存。
 */
var VERSION = 'v1';
var CACHE = 'builda-pwa-' + VERSION;
var CORE = [
  './', './index.html', './lib.html', './manifest.webmanifest',
  './icons/icon-192.png', './icons/icon-512.png', './icons/icon-maskable-512.png',
  './icons/apple-touch-icon.png', './icons/favicon-32.png'
];

self.addEventListener('install', function (e) {
  e.waitUntil((async function () {
    var c = await caches.open(CACHE);
    await Promise.all(CORE.map(function (u) {
      return c.add(new Request(u, { cache: 'reload' })).catch(function () {});
    }));
    try { await self.skipWaiting(); } catch (_) {}
  })());
});

self.addEventListener('activate', function (e) {
  e.waitUntil((async function () {
    var ks = await caches.keys();
    await Promise.all(ks.filter(function (k) {
      return k.indexOf('builda-pwa-') === 0 && k !== CACHE;
    }).map(function (k) { return caches.delete(k); }));
    try { await self.clients.claim(); } catch (_) {}
  })());
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  var isNav = req.mode === 'navigate' || /\.html?$/.test(url.pathname) || url.pathname.slice(-1) === '/';
  if (isNav) {
    e.respondWith((async function () {
      var cache = await caches.open(CACHE);
      var key = url.origin + url.pathname;
      try {
        var resp = await fetch(req);
        if (resp && resp.ok) { try { cache.put(key, resp.clone()); } catch (_) {} }
        return resp;
      } catch (_) {
        var m = (await cache.match(key)) || (await cache.match(req, { ignoreSearch: true })) || (await cache.match('./index.html'));
        if (m) return m;
        return new Response('离线状态，且本页尚未缓存。请联网后重试。', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
      }
    })());
    return;
  }

  e.respondWith((async function () {
    var cache = await caches.open(CACHE);
    var hit = await cache.match(req, { ignoreSearch: true });
    if (hit) return hit;
    try {
      var resp = await fetch(req);
      if (resp && resp.ok) { try { cache.put(req, resp.clone()); } catch (_) {} }
      return resp;
    } catch (_) {
      return new Response('', { status: 504 });
    }
  })());
});

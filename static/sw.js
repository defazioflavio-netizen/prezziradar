// Service worker: rende il sito installabile come app e funzionante anche offline (ultima versione vista)
var CACHE = 'pr-v1';
self.addEventListener('install', function (e) { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin || req.url.indexOf('/api/') > -1) return;
  e.respondWith(fetch(req).then(function (res) {
    var copia = res.clone();
    caches.open(CACHE).then(function (c) { c.put(req, copia); });
    return res;
  }).catch(function () { return caches.match(req); }));
});

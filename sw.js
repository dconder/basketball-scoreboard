// Offline support: keeps a copy of the scoreboard on the device so it opens with no internet.
// With internet, the page always loads the latest version (and saves it). With no internet, or a
// connection too slow to answer within a few seconds, it opens the saved copy instead.
const CACHE = 'scoreboard-v3';
const FILES = ['./', './index.html', './manifest.webmanifest', './icon-180.png', './icon-512.png'];
const NETWORK_WAIT_MS = 3000;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  // The page is one file, so any visit (including ?display) uses the saved index.html.
  const key = req.mode === 'navigate' ? './index.html' : req;
  e.respondWith(caches.open(CACHE).then(async cache => {
    // A page-load request can't be re-sent with options, so fetch its URL instead.
    const fresh = fetch(req.mode === 'navigate' ? req.url : req, { cache: 'no-cache', credentials: 'same-origin' }).then(res => {
      if (res.ok) cache.put(key, res.clone());
      return res;
    }).catch(() => null);
    e.waitUntil(fresh);
    const timeout = new Promise(r => setTimeout(() => r(null), NETWORK_WAIT_MS));
    const res = await Promise.race([fresh, timeout]);
    if (res && res.ok) return res;
    const saved = await cache.match(key, { ignoreSearch: true });
    return saved || res || (await fresh) || new Response('Offline', { status: 503 });
  }));
});

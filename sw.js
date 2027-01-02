const CACHE_NAME = 'absolute-cinema-v438-4-mediaverse-turbo-posters';
const POSTER_CACHE_NAME = 'mv-posters-v1';
const CORE_ASSETS = [
  './',
  './index.html',
  './mediaverse.html',
  './atlas-data.js',
  './onepiece-data.js',
  './onepiece-variants.js',
  './onepiece-arcs.js',
  './onepiece-crews.js',
  './gallery-timeline-patch.js',
  './characters-data.js',
  './weapons-data.js',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './intro-voice.mp3',
  './asset-1.jpg'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(CORE_ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k.startsWith('absolute-cinema-') && k !== CACHE_NAME).map(k => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  if (event.request.url.includes('box_office.json')) { event.respondWith(fetch(event.request, { cache: 'no-store' })); return; }
  if (event.request.url.includes('doomsday-codex.html')) { event.respondWith(fetch(event.request, { cache: 'no-store' })); return; }
  if (event.request.url.includes('variants-codex.html')) { event.respondWith(fetch(event.request, { cache: 'no-store' })); return; }
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);

  // Cache-first runtime caching for MediaVerse poster CDNs (instant 0ms poster reloads)
  if (url.hostname === 'wsrv.nl' || url.hostname === 'images.weserv.nl' || url.hostname === 'static.tvmaze.com') {
    event.respondWith(
      caches.open(POSTER_CACHE_NAME).then(cache =>
        cache.match(req).then(cached => cached || fetch(req).then(res => {
          if (res && (res.ok || res.type === 'opaque')) {
            cache.put(req, res.clone()).catch(() => {});
          }
          return res;
        }))
      )
    );
    return;
  }

  if (url.origin !== self.location.origin) return;

  // Network-first for HTML/navigation so newly uploaded versions appear immediately (cache fallback offline)
  if (req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('/')) {
    event.respondWith(
      fetch(req, { cache: 'no-store' })
        .then(res => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then(c => c.put(req, copy)).catch(() => {});
          }
          return res;
        })
        .catch(() => caches.match(req).then(c => c || caches.match('./index.html')))
    );
    return;
  }

  event.respondWith(
    caches.match(req).then(cached => cached || fetch(req).then(res => {
      if (res && res.ok) {
        const copy = res.clone();
        caches.open(CACHE_NAME).then(c => c.put(req, copy)).catch(() => {});
      }
      return res;
    }))
  );
});

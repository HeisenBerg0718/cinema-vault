const CACHE_NAME = 'absolute-cinema-v438-5-perf-fixes';
const DATA_CACHE_NAME = 'absolute-cinema-data-v1';
const POSTER_CACHE_NAME = 'mv-posters-v1';
const MAX_POSTER_ENTRIES = 300;

// Lightweight app shell only (~7.3 MB instead of ~66 MB); heavy codex data bundles cache lazily on first use
const CORE_ASSETS = [
  './',
  './index.html',
  './gallery-timeline-patch.js',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './intro-voice.mp3',
  './asset-1.jpg'
];

const LAZY_DATA_RE = /\/(characters-data|weapons-data|atlas-data|onepiece-[a-z-]+)\.js$|\/mediaverse\.html$/i;

async function trimCache(cacheName, maxEntries) {
  try {
    const cache = await caches.open(cacheName);
    const keys = await cache.keys();
    if (keys.length > maxEntries) {
      const excess = keys.length - maxEntries;
      await Promise.all(keys.slice(0, excess).map(k => cache.delete(k)));
    }
  } catch (_) {}
}

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache =>
      Promise.allSettled(
        CORE_ASSETS.map(asset =>
          cache.add(asset).catch(() => {})
        )
      )
    ).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(
        keys
          .filter(k => k.startsWith('absolute-cinema-') && k !== CACHE_NAME && k !== DATA_CACHE_NAME)
          .map(k => caches.delete(k))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);

  // Always network-fresh for dynamic JSON & standalone codex viewers
  if (
    url.pathname.endsWith('box_office.json') ||
    url.pathname.endsWith('doomsday-codex.html') ||
    url.pathname.endsWith('variants-codex.html')
  ) {
    event.respondWith(
      fetch(req, { cache: 'no-store' }).catch(() => caches.match(req))
    );
    return;
  }

  // Cache-first runtime caching for MediaVerse poster CDNs (bounded to MAX_POSTER_ENTRIES)
  if (url.hostname === 'wsrv.nl' || url.hostname === 'images.weserv.nl' || url.hostname === 'static.tvmaze.com') {
    event.respondWith(
      caches.open(POSTER_CACHE_NAME).then(cache =>
        cache.match(req).then(cached => cached || fetch(req).then(res => {
          if (res && (res.ok || res.type === 'opaque')) {
            cache.put(req, res.clone()).then(() => trimCache(POSTER_CACHE_NAME, MAX_POSTER_ENTRIES)).catch(() => {});
          }
          return res;
        }).catch(() => new Response('', { status: 504, statusText: 'Offline' })))
      )
    );
    return;
  }

  if (url.origin !== self.location.origin) return;

  // Cache-first runtime caching for lazy-loaded heavy codex data bundles (preserves ?v= cache-busting)
  if (LAZY_DATA_RE.test(url.pathname)) {
    event.respondWith(
      caches.open(DATA_CACHE_NAME).then(cache =>
        cache.match(req).then(cached => cached || fetch(req).then(res => {
          if (res && res.ok) {
            cache.put(req, res.clone()).catch(() => {});
          }
          return res;
        }).catch(() => caches.match(req, { ignoreSearch: true })))
      )
    );
    return;
  }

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

  // Cache-first with offline fallback for remaining same-origin assets
  event.respondWith(
    caches.match(req).then(cached => cached || fetch(req).then(res => {
      if (res && res.ok) {
        const copy = res.clone();
        caches.open(CACHE_NAME).then(c => c.put(req, copy)).catch(() => {});
      }
      return res;
    }).catch(() => caches.match(req, { ignoreSearch: true })))
  );
});

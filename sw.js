/* eslint-env serviceworker */
/* eslint-disable no-restricted-globals */
// Bump to drop everything the previous version cached.
const CACHE_NAME = 'rinx-hc-v2';
const PRECACHE_URLS = [
  '/',
  '/styles/styles.css',
  '/scripts/aem.js',
  '/scripts/scripts.js',
  '/icons/rinxlogo.png',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS)),
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key)),
    )),
  );
  self.clients.claim();
});

// Pages and code (HTML, JS, CSS, JSON) on this site are checked with the
// server on every load instead of coming from the browser's HTTP cache, which
// may keep them for hours (max-age 7200-14400). An unchanged file costs a
// small 304. Without this, the installed app kept showing an old header and
// hero for hours after an update.
const FRESH = /\.(?:js|css|json|html)$/;

function fresh(request) {
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return fetch(request);
  if (request.mode === 'navigate') {
    // A navigation can't be re-sent with new options, so fetch its URL; a
    // redirect is passed on as one.
    return fetch(url.href, { cache: 'no-cache', credentials: 'same-origin' })
      .then((response) => (response.redirected ? Response.redirect(response.url, 302) : response));
  }
  if (FRESH.test(url.pathname)) return fetch(request, { cache: 'no-cache' });
  return fetch(request);
}

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  // Leave Google Analytics alone: every hit has a unique URL, so caching
  // them would grow the cache without bound.
  if (/(^|\.)(googletagmanager|google-analytics)\.com$/.test(new URL(event.request.url).hostname)) return;
  event.respondWith(
    fresh(event.request)
      .then((response) => {
        const clone = response.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
        return response;
      })
      .catch(() => caches.match(event.request)),
  );
});

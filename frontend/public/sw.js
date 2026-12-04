// Minimal service worker: it only makes the app installable and keeps the page shell
// available when the network drops. API answers are never cached.
const CACHE = "jt-shell-v1";
const NEVER_CACHE = ["/api/", "/_allauth/", "/admin", "/accounts/"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(["/", "/manifest.webmanifest"])));
});

self.addEventListener("activate", (event) => {
  // Remove caches left by older versions of this file.
  event.waitUntil(
    caches.keys().then((names) => Promise.all(names.filter((n) => n !== CACHE).map((n) => caches.delete(n)))),
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || NEVER_CACHE.some((start) => url.pathname.startsWith(start))) return;

  if (request.mode === "navigate") {
    // Pages: network first, the cached shell when offline. Every good answer refreshes the
    // shell so it always points at the newest build's files.
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response.ok) {
            const copy = response.clone();
            caches.open(CACHE).then((cache) => cache.put("/", copy));
          }
          return response;
        })
        .catch(() => caches.match("/")),
    );
  } else if (url.pathname.startsWith("/assets/")) {
    // Built files have hashed names, so a cached copy never goes stale. Only good answers are
    // kept; old builds' files pile up in the cache, which is acceptable for this small app.
    event.respondWith(
      caches.match(request).then(
        (hit) =>
          hit ||
          fetch(request).then((response) => {
            if (response.ok) {
              const copy = response.clone();
              caches.open(CACHE).then((cache) => cache.put(request, copy));
            }
            return response;
          }),
      ),
    );
  }
});

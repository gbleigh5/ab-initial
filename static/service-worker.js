const CACHE_NAME = "agency-banking-v1";
const ASSETS = [
  "/ui/",
  "/ui/login/",
  "/static/ui.css",
  "/static/ui.js",
  "/static/manifest.json",
  "/static/branding/DMDI-Green-Logo.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS))
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  event.respondWith(
    caches.match(request).then((cached) => cached || fetch(request))
  );
});

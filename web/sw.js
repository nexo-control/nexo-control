// Avisos de Nexo en el móvil aunque esté en otra aplicación o con la pantalla apagada.
"use strict";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("push", (e) => {
  let d = { titulo: "Nexo", texto: "" };
  try { d = e.data.json(); } catch (err) { /* aviso sin datos */ }
  e.waitUntil(self.registration.showNotification(d.titulo, {
    body: d.texto,
    icon: "nexo-192.png",
    badge: "nexo-192.png",
    tag: "nexo-vscode",
    renotify: true,
    vibrate: [200, 100, 200],
    data: { url: "/#leer" },
  }));
});

// Al tocar el aviso: se abre Nexo (o se trae delante) y lee la respuesta
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  e.waitUntil((async () => {
    const abiertas = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const c of abiertas) {
      if ("focus" in c) { c.postMessage({ tipo: "leer" }); return c.focus(); }
    }
    return self.clients.openWindow("/#leer");
  })());
});

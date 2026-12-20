// src/worker/_worker.js — Pages Advanced Mode (loop nocturno 14 dic 2026).
//
// Cloudflare Pages en Direct Upload NO procesa _headers (se sirve como
// archivo estático; verificado en vivo 14 dic: /_headers respondía 200
// sin aplicar cabeceras). Un _worker.js autocontenido en la raíz sí se
// despliega como Worker del proyecto: pasa todo a los activos estáticos
// y agrega las cabeceras de seguridad a cada respuesta. Mismo patrón
// probado en Gangaka. Sin CSP a propósito (scripts/estilos inline).
const SECURITY_HEADERS = {
  "X-Frame-Options": "DENY",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
  "Cross-Origin-Opener-Policy": "same-origin",
};

export default {
  async fetch(request, env) {
    const response = await env.ASSETS.fetch(request);
    const headers = new Headers(response.headers);
    for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
      headers.set(name, value);
    }
    // Solo el widget /embed/ puede incrustarse en sitios ajenos
    // (blogs/Notion/Discord); el resto sigue DENY anti-clickjacking.
    const path = new URL(request.url).pathname;
    if (path === "/embed" || path.startsWith("/embed/")) {
      headers.delete("X-Frame-Options");
      headers.set("Content-Security-Policy", "frame-ancestors *");
    }
    // API JSON pública sin clave: CORS abierto solo en /api/* para
    // creadores y agentes; caché 1 hora (loop 20 dic 2026).
    if (path.startsWith("/api/")) {
      headers.set("Access-Control-Allow-Origin", "*");
      headers.set("Cache-Control", "public, max-age=3600");
      headers.set("X-Robots-Tag", "noindex");
    }
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
  },
};

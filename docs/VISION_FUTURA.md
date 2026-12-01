# Visión futura — TrabajaIA

Decisiones de Cassiel, 1 dic 2026. No es trabajo inmediato: es la dirección
del proyecto. Cuando toque cada parte, se revisa cómo ponerla.

## 1. Personalización por país

- El visitante ve el sitio adaptado a su país (México, Argentina, Colombia,
  etc.): las plataformas más recomendadas según su idioma y su experiencia.
- Base técnica: la misma detección que la moneda local (zona horaria +
  idioma del navegador, sin IP ni backend).
- Implica: cada plataforma/rol necesita saber a qué países va dirigido
  (elegibilidad por país, idioma requerido, nivel de experiencia).

## 2. Página multipropósito

- No solo vacantes: una parte de feed con noticias importantes,
  recomendaciones y tips sobre trabajo remoto y entrenamiento de IA.

## 3. Cuentas de usuario

- Cada visitante puede crear su cuenta y ver a qué puestos ya se postuló
  (seguimiento de postulaciones).
- Al registrarse ingresa sus datos de perfil (experiencia, áreas, idioma,
  paga deseada): nada que sea peligroso para su privacidad.
- La página le recomienda vacantes según su perfil.

## 4. Newsletter personalizado

- Con los datos del perfil, se le envía un newsletter con vacantes nuevas
  para su perfil.
- Todas las vacantes del newsletter llevan el link de referidos de Cassiel.

## 5. Regla de publicación: solo con referido (decisión 1 dic 2026)

- En general, en la página solo se publican vacantes/plataformas que
  tengan link de referidos, porque el sitio necesita ganar dinero.
- Si una vacante o una plataforma no tiene link de referidos, se omite.
- Implicación inmediata: hoy los 24 `referral_url` están en `null`, así
  que aplicar la regla hoy dejaría el sitio vacío. Secuencia:
  1. Investigación de programas de referidos (en curso, ver
     `docs/REFERIDOS.md`).
  2. Cassiel saca sus links de sus cuentas en cada plataforma.
  3. Se cargan en `data/platforms.json`.
  4. Se activa el filtro "solo con referido" en el sync/build: el sync
     solo publica roles cuya plataforma tenga `referral_url`; los roles ya
     publicados de plataformas sin referido se ocultan (los datos no se
     borran).

## Fases (propuesta)

- Fase 1 (ahora): vacantes + moneda local + referidos.
- Fase 2 (necesita backend): cuentas, seguimiento de postulaciones,
  recomendaciones por perfil, newsletter, feed.
- Fase 3: personalización por país (contenido y plataformas recomendadas
  por país/idioma/experiencia).

## Notas técnicas

- Cuentas + newsletter + seguimiento necesitan backend (no es sitio
  estático). Opciones a evaluar cuando toque: Cloudflare Workers + D1/KV,
  o un servicio externo. Nada decidido.
- Privacidad: pedir solo lo necesario para recomendar; nada sensible (sin
  documentos, sin datos bancarios, sin contraseñas de terceros).

# Diseño técnico: Capa Premium de Alertas Telegram (TrabajaIA)

- **Estado:** Diseño listo (Prioridad 3, meses 2–3). **Sin cobro ni pasarela activa todavía.**
- **Objetivo:** Ofrecer alertas instantáneas y filtradas por país/categoría/tarifa sobre el pipeline diario existente (`scripts/daily_pipeline.py` + `data/roles.json`), manteniendo el canal público gratuito como embudo.

## 1. Arquitectura sobre el pipeline diario

```
daily_pipeline.py (cron diario)
        │
        ▼
  data/roles.json (snapshot normalizado y deduplicado)
        │
        ├──► diff_roles(prev, curr) ──► nuevas vacantes verificadas
        │                                    │
        │                                    ├──► Canal público Telegram (resumen diario, gratis)
        │                                    └──► Dispatcher Premium (cola filtrada por suscriptor)
        ▼
  Registro de entregas (sent_ids.json / KV) para idempotencia
```

## 2. Segmentación de niveles (propuesta para validar con Cassiel)

| Nivel | Precio objetivo | Frecuencia | Filtros | Valor añadido |
| :--- | :--- | :--- | :--- | :--- |
| **Gratis (público)** | \$0 | 1 resumen diario | Ninguno | Embudo hacia TrabajaIA |
| **Pro Mensual** | Pendiente de aprobación | Inmediata al detectar | País (`MX/CO/AR/CL/PE`), tarifa mínima USD/h, categoría | Aviso temprano + enlace directo + nota de cobro neto |

## 3. Formato de mensaje premium

- Título del rol + plataforma + país elegible
- Rango salarial publicado (USD/h)
- Estimación rápida de neto por fintech (enlace a `/cobrar-usd-latam/`)
- Fecha de verificación y botón a la ficha completa en TrabajaIA

## 4. Guardrails antes de cobrar

1. No activar cobros (Stripe / Lemon Squeezy / Mercado Pago) hasta que Cassiel autorice pricing, términos y reembolsos.
2. Mantener idempotencia por `(chat_id, role_id)` para evitar alertas duplicadas.
3. Métrica previa requerida: ≥500 suscriptores en canal público o lista de espera validada.

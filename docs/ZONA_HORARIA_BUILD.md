# Zona horaria del build: America/Mexico_City

## Problema

El build corre en una VM con reloj en UTC. Entre las 00:00 y las 05:59 UTC
(18:00–23:59 del día anterior en México), `date.today()` devolvía el día
siguiente al de México: las páginas nuevas decían «4 dic» aunque en hora
de México aún era 3 dic. Ocurrió en el índice de saturación
(`/saturacion/`, ventana «hasta el 4 de diciembre de 2026») y en la
calculadora de poder adquisitivo (fecha del snapshot de Gangaka).

## Regla

TODA fecha que produce el build sale de un solo helper:

```python
from fechas import hoy_mexico  # scripts/fechas.py

hoy_mexico()  # date actual en America/Mexico_City (zoneinfo, sin horario de verano)
```

Puntos que lo usan:

| Uso | Dónde |
| --- | --- |
| Frescura de roles («Verificado hoy / hace N días») | `scripts/build.py`: `freshness_label()` |
| Aviso de rol desactualizado (> 30 días) | `scripts/build.py`: `is_stale()` |
| Ventana de 30 días del índice de saturación | `scripts/build.py`: `saturacion_por_plataforma()`, página `/saturacion/` y `/en/saturation/` |
| `lastmod` del sitemap (solo si no hay roles abiertos) | `scripts/build.py`: `build_site()` |
| Fecha por defecto al sincronizar tasas (`data/rates.json`) | `scripts/sync_vacancies.py` |
| Fecha por defecto al ingerir un rol nuevo | `scripts/ingest.py`: `merge_roles()` |
| Fecha por defecto del snapshot de Gangaka | `scripts/snapshot_gangaka.py` (`--date`) |
| Fecha por defecto de re-verificación | `scripts/reverify_roles.py` (`--date`) |

## Lo que NO cambia

Las fechas de los DATOS son fechas reales y no pasan por el helper:
`first_seen` y `last_verified` en `data/roles.json`, fechas de guías
(`date`/`updated` en `data/posts/`), fechas de pago y `source_date` del
snapshot. Tampoco las fechas de la API de tasas de cambio (vienen del
payload, en UTC, y se conservan tal cual).

## Tests

- `test_hoy_mexico_es_la_fecha_en_america_mexico_city`: el helper
  coincide con `datetime.now(ZoneInfo("America/Mexico_City"))`.
- `test_frescura_usa_fecha_de_mexico_por_defecto`: con `hoy_mexico`
  fijado a 2026-12-03, un rol verificado ese día dice «Verificado hoy».
- `test_build_saturacion_ventana_en_hora_de_mexico`: con `hoy_mexico`
  fijado a 2026-12-03, `/saturacion/` dice «al 3 de diciembre de 2026»
  y nunca «4 de diciembre de 2026» (ni en inglés).
- Los tests que fijaban fechas con `_date.today()` (UTC) ahora usan
  `B.hoy_mexico()` para que el cómputo coincida con el build.

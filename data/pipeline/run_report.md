# Reporte del Pipeline — 2027-01-01

- **Estado general:** `degraded` (dry_run=False)
- **Ejecutado (UTC):** `2027-01-01T07:57:13Z`
- **Roles en catálogo:** 133 (+0 nuevos, 0 actualizados, 247 en cuarentena, 156 duplicados)
- **FX USD→MXN:** `20.0213` MXN (fecha `2027-01-01`, fuente `ExchangeRate-API (open.er-api.com)`, estado `ok`)
- **Frescura abiertos:** 114 vigentes, 14 por revisar (> 14d), 2 obsoletos (> 30d)

## Fuentes ATS

| Fuente | ATS | Modo efectivo | Traídas | Publicables | Cuarentena | Duplicados | Error |
|---|---|---|---|---|---|---|---|
| `mercor-ashby` | `ashby` | `quarantine_only` | 98 | 0 | 98 | 0 | — |
| `appen-greenhouse` | `greenhouse` | `quarantine_only` | 19 | 0 | 19 | 0 | — |
| `invisible-greenhouse` | `greenhouse` | `quarantine_only` | 5 | 0 | 5 | 0 | — |
| `afterquery-ashby` | `ashby` | `disabled` | 0 | 0 | 0 | 0 | — |
| `handshake-ashby` | `ashby` | `disabled` | 0 | 0 | 0 | 0 | — |
| `appen-lever` | `lever` | `disabled` | 0 | 0 | 0 | 0 | — |
| `scaleai-greenhouse` | `greenhouse` | `disabled` | 0 | 0 | 0 | 0 | — |
| `turing-greenhouse` | `greenhouse` | `disabled` | 0 | 0 | 0 | 0 | — |
| `prolific-greenhouse` | `greenhouse` | `disabled` | 0 | 0 | 0 | 0 | — |
| `anyoneai-board` | `anyoneai_board` | `publish` | 185 | 0 | 76 | 109 | — |
| `terac-board` | `terac_board` | `publish` | 37 | 0 | 27 | 10 | — |
| `alignerr-board` | `alignerr_board` | `publish` | 49 | 0 | 12 | 37 | — |
| `micro1-sitemap` | `micro1_sitemap` | `quarantine_only` | 10 | 0 | 10 | 0 | — |

## Excepciones y alertas

- **[WARNING]** `stale_role` (`market-research-expert-insights-ai-trainer-mercor`): Rol abierto con 34 días sin verificar (last_verified=2026-11-28)
- **[WARNING]** `stale_role` (`data-analysis-expert-evaluator-mercor`): Rol abierto con 34 días sin verificar (last_verified=2026-11-28)

# Reporte del Pipeline — 2026-12-29

- **Estado general:** `degraded` (dry_run=False)
- **Ejecutado (UTC):** `2026-12-29T16:08:42Z`
- **Roles en catálogo:** 132 (+0 nuevos, 78 actualizados, 234 en cuarentena, 155 duplicados)
- **FX USD→MXN:** `19.9066` MXN (fecha `2026-12-29`, fuente `ExchangeRate-API (open.er-api.com)`, estado `ok`)
- **Frescura abiertos:** 106 vigentes, 20 por revisar (> 14d), 5 obsoletos (> 30d)

## Fuentes ATS

| Fuente | ATS | Modo efectivo | Traídas | Publicables | Cuarentena | Duplicados | Error |
|---|---|---|---|---|---|---|---|
| `mercor-ashby` | `ashby` | `quarantine_only` | 97 | 0 | 97 | 0 | — |
| `appen-greenhouse` | `greenhouse` | `quarantine_only` | 19 | 0 | 19 | 0 | — |
| `invisible-greenhouse` | `greenhouse` | `quarantine_only` | 5 | 0 | 5 | 0 | — |
| `afterquery-ashby` | `ashby` | `disabled` | 0 | 0 | 0 | 0 | — |
| `handshake-ashby` | `ashby` | `disabled` | 0 | 0 | 0 | 0 | — |
| `appen-lever` | `lever` | `disabled` | 0 | 0 | 0 | 0 | — |
| `scaleai-greenhouse` | `greenhouse` | `disabled` | 0 | 0 | 0 | 0 | — |
| `turing-greenhouse` | `greenhouse` | `disabled` | 0 | 0 | 0 | 0 | — |
| `prolific-greenhouse` | `greenhouse` | `disabled` | 0 | 0 | 0 | 0 | — |
| `anyoneai-board` | `anyoneai_board` | `publish` | 175 | 0 | 66 | 109 | — |
| `terac-board` | `terac_board` | `publish` | 39 | 0 | 30 | 9 | — |
| `alignerr-board` | `alignerr_board` | `publish` | 44 | 0 | 7 | 37 | — |
| `micro1-sitemap` | `micro1_sitemap` | `quarantine_only` | 10 | 0 | 10 | 0 | — |

## Excepciones y alertas

- **[WARNING]** `stale_role` (`quality-assurance-rater-spanish-speakers-in-mexico-telus`): Rol abierto con 34 días sin verificar (last_verified=2026-11-25)
- **[WARNING]** `stale_role` (`spanish-bilingual-expert-mexico-micro1`): Rol abierto con 34 días sin verificar (last_verified=2026-11-25)
- **[WARNING]** `stale_role` (`mexican-spanish-linguistic-expert-mercor`): Rol abierto con 34 días sin verificar (last_verified=2026-11-25)
- **[WARNING]** `stale_role` (`market-research-expert-insights-ai-trainer-mercor`): Rol abierto con 31 días sin verificar (last_verified=2026-11-28)
- **[WARNING]** `stale_role` (`data-analysis-expert-evaluator-mercor`): Rol abierto con 31 días sin verificar (last_verified=2026-11-28)

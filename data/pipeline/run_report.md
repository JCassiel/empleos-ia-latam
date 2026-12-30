# Reporte del Pipeline — 2026-12-30

- **Estado general:** `degraded` (dry_run=False)
- **Ejecutado (UTC):** `2026-12-30T11:42:55Z`
- **Roles en catálogo:** 132 (+0 nuevos, 0 actualizados, 240 en cuarentena, 155 duplicados)
- **FX USD→MXN:** `19.8993` MXN (fecha `2026-12-30`, fuente `ExchangeRate-API (open.er-api.com)`, estado `ok`)
- **Frescura abiertos:** 106 vigentes, 16 por revisar (> 14d), 9 obsoletos (> 30d)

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
| `anyoneai-board` | `anyoneai_board` | `publish` | 175 | 0 | 66 | 109 | — |
| `terac-board` | `terac_board` | `publish` | 39 | 0 | 30 | 9 | — |
| `alignerr-board` | `alignerr_board` | `publish` | 49 | 0 | 12 | 37 | — |
| `micro1-sitemap` | `micro1_sitemap` | `quarantine_only` | 10 | 0 | 10 | 0 | — |

## Excepciones y alertas

- **[WARNING]** `stale_role` (`quality-assurance-rater-spanish-speakers-in-mexico-telus`): Rol abierto con 35 días sin verificar (last_verified=2026-11-25)
- **[WARNING]** `stale_role` (`android-ai-evaluator-spanish-mexico-outlier`): Rol abierto con 31 días sin verificar (last_verified=2026-11-29)
- **[WARNING]** `stale_role` (`spanish-bilingual-expert-mexico-micro1`): Rol abierto con 35 días sin verificar (last_verified=2026-11-25)
- **[WARNING]** `stale_role` (`mexican-spanish-linguistic-expert-mercor`): Rol abierto con 35 días sin verificar (last_verified=2026-11-25)
- **[WARNING]** `stale_role` (`market-research-expert-insights-ai-trainer-mercor`): Rol abierto con 32 días sin verificar (last_verified=2026-11-28)
- **[WARNING]** `stale_role` (`data-analysis-expert-evaluator-mercor`): Rol abierto con 32 días sin verificar (last_verified=2026-11-28)
- **[WARNING]** `stale_role` (`rubrics-expert-generalist-mercor`): Rol abierto con 31 días sin verificar (last_verified=2026-11-29)
- **[WARNING]** `stale_role` (`rubrics-expert-technology-software-mercor`): Rol abierto con 31 días sin verificar (last_verified=2026-11-29)
- **[WARNING]** `stale_role` (`spanish-linguistic-expert-mercor`): Rol abierto con 31 días sin verificar (last_verified=2026-11-29)

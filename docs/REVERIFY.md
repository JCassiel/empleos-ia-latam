# Re-verificación de roles (P2-2)

Lectura semiautomatizada de los tableros + verificación humana. El
objetivo: saber qué roles siguen abiertos sin abrir 15 URLs a mano cada
vez, sin cerrar nunca nada por accidente.

## El flujo (dos pasos, siempre en este orden)

### 1. `check` — la máquina lee, no decide

```bash
python3 scripts/reverify_roles.py check
```

Pide cada URL de los roles abiertos con un User-Agent identificable
(`TrabajaIA/1.0`), espera medio segundo entre peticiones y escribe:

- `docs/REVERIFY_AAAA-MM-DD.md` — informe legible, con el veredicto y la
  evidencia de cada rol.
- `docs/reverify-AAAA-MM-DD.json` — mismo informe en JSON.

Veredictos:

| Veredicto | Qué significa | Qué hacer |
|---|---|---|
| `listed` | El título del rol aparece en la página de la fuente | Confirmar en el navegador que sigue abierto **en la plataforma** y anotarlo en las confirmaciones |
| `likely_closed` | La página visible dice que ya no acepta solicitudes | Verificar en el navegador antes de cerrar |
| `gone` | La página devuelve 404/410 | Verificar en el navegador antes de cerrar |
| `redirected` | La URL redirige a un índice genérico | Revisar en el navegador |
| `blocked` | 403/429/5xx o error de red (anti-bot, p. ej. Mercor y TELUS) | Revisar en el navegador |
| `uncertain` | HTTP 200 sin señales claras | Revisar en el navegador |

**`listed` no es prueba de que el rol siga abierto en la plataforma:**
la fuente puede ser un agregador (aitrainer.work, talent.com) que
conserve listados viejos. Por eso el paso humano es obligatorio.

**`check` nunca escribe en `data/roles.json`.** No cierra roles ni
actualiza `last_verified`.

### 2. `apply` — la persona confirma

La persona revisa los roles en el navegador (los que el informe marca
y los que quiera) y escribe un JSON de confirmaciones:

```json
{
  "rubrics-expert-generalist-mercor": {
    "still_open": true,
    "evidence": "La publicación sigue activa en work.mercor.com (revisado en el navegador)",
    "checked_on": "2026-12-02"
  },
  "search-engine-evaluator-spanish-rws": {
    "still_open": false,
    "evidence": "Lever muestra 'This job is no longer available'",
    "checked_on": "2026-12-02"
  }
}
```

```bash
python3 scripts/reverify_roles.py apply --confirmations confirmaciones.json [--dry-run]
```

- `still_open: true` → actualiza `last_verified` a `checked_on`.
- `still_open: false` → cierra el rol con `closed_reason = evidence`
  (pasa por `ingest.py`, que exige el motivo — regla P2-6).
- Sin `evidence` no se aplica nada. Sin fecha se usa la de hoy; una
  fecha futura se rechaza. Los roles que no están en el archivo no se
  tocan. `--dry-run` muestra lo que haría sin escribir.

Después de `apply`: `python3 scripts/build.py --check`, build, deploy y
commit como siempre.

## Primera corrida (2 dic 2026)

`docs/REVERIFY_2026-12-02.md`: 12 `listed`, 3 `blocked` (los 2 de
Mercor en work.mercor.com y el de TELUS en jobs.telusdigital.com, todos
403 anti-bot desde la VM), 0 candidatos a cierre. La corrección del
clasificador para no leer `<script>` se probó con el falso positivo de
talent.com (su catálogo de mensajes contiene "no longer accepting" sin
que el rol haya cerrado).

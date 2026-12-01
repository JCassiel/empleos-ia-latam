# Diseño Fase B — base de datos, dbt y orquestación (propuesta)

> **Propuesta, no decisión final.** Este documento prepara la Fase B
> (enero–febrero 2027, plan de proyección). Las decisiones abiertas al
> final las resuelve Cassiel cuando empiece la fase. Nada de esto toca
> el sitio en vivo: la migración es progresiva y el build actual sigue
> funcionando durante toda la transición.

## Principio

No reescribir: el JSON sigue siendo el contrato y la exportación.
La base de datos se convierte en la fuente de verdad **por dentro**,
el build sigue leyendo JSON y el sitio sigue siendo estático. Cada
paso tiene una prueba de paridad (lo que sale es igual a lo que hay).

## Paso 1 — DuckDB como almacén analítico

**Propuesta: DuckDB primero, Postgres después.** DuckDB es un solo
archivo, cero operación, SQL nativo y encaja con el pipeline actual
(un proceso diario que lee JSON y genera un sitio). Postgres entra
cuando el backend necesite escrituras concurrentes (cuentas,
seguimiento de postulaciones) — no antes.

Esquema (espejo de `data/schemas/*.schema.json`):

```sql
-- roles: un renglón por rol, PK id
CREATE TABLE roles (
  id VARCHAR PRIMARY KEY,
  title VARCHAR NOT NULL,
  platform VARCHAR NOT NULL,
  platform_id VARCHAR NOT NULL,
  location VARCHAR NOT NULL,
  type VARCHAR NOT NULL,
  summary VARCHAR NOT NULL,
  source VARCHAR NOT NULL,
  difficulty VARCHAR NOT NULL CHECK (difficulty IN ('sencilla','media','alta')),
  hours_per_week DOUBLE CHECK (hours_per_week IS NULL OR hours_per_week > 0),
  pay VARCHAR,
  pay_note VARCHAR,
  url VARCHAR NOT NULL CHECK (url LIKE 'https://%'),
  mexico_eligible BOOLEAN NOT NULL,
  first_seen DATE NOT NULL,
  published DATE,
  closes DATE,
  status VARCHAR NOT NULL CHECK (status IN ('open','closed')),
  updated_at TIMESTAMP DEFAULT current_timestamp
);
CREATE TABLE platforms (
  id VARCHAR PRIMARY KEY,
  name VARCHAR NOT NULL,
  pay_range VARCHAR NOT NULL,
  focus VARCHAR NOT NULL,
  website VARCHAR NOT NULL CHECK (website LIKE 'https://%'),
  apply_url VARCHAR NOT NULL CHECK (apply_url LIKE 'https://%'),
  referral_url VARCHAR,
  mexico_eligible VARCHAR NOT NULL CHECK (mexico_eligible IN ('true','false','unverified')),
  notes VARCHAR,
  status VARCHAR NOT NULL CHECK (status IN ('active','paused'))
);
CREATE TABLE rates (
  date DATE NOT NULL,
  currency VARCHAR NOT NULL,
  rate DOUBLE NOT NULL CHECK (rate > 0),
  PRIMARY KEY (date, currency)
);
```

Scripts nuevos (en `scripts/`):

- `load_duckdb.py` — lee `data/*.json`, valida primero con el
  esquema JSON Schema y hace upsert por `id` (conserva `first_seen`).
- `export_json.py` — DB → `data/*.json`, para que `build.py` siga
  funcionando sin cambios durante la transición.

Prueba de paridad: exportar y comparar con el JSON actual — debe ser
idéntico (mismo contenido, mismo orden).

## Paso 2 — Modelos dbt (bronze → silver → gold)

- **bronze:** carga cruda del JSON tal cual (`stg_roles`,
  `stg_platforms`, `stg_rates`).
- **silver:** tipado y limpieza + tests dbt (unique `id`, not_null en
  requeridos, accepted_values en dificultad/estado, `pay` con formato
  válido, `url` https).
- **gold:** marts listos para el sitio y el análisis:
  - `mart_roles_open` — roles abiertos con `monthly_usd` calculado
    (misma fórmula que `build.py`: tope × horas × 4.33).
  - `mart_platforms_pay` — paga mínima, máxima y mediana por
    plataforma; número de roles abiertos.
  - `mart_sync_decisions` — decisiones ADD/SKIP por día (del log JSON
    del sync), para auditar la calidad del pipeline.

## Paso 3 — Prefect para orquestar el sync diario

**Propuesta: Prefect, no Airflow.** Python nativo, más ligero y con
plan gratuito suficiente para un DAG diario. El DAG hace:
extract (seen_vacancies) → validate (jsonschema + reglas HARD_SKIP)
→ load (DuckDB) → build → deploy, con reintentos y alerta si falla
(log + aviso).

Secuencia: primero en modo sombra (corre junto al cron actual sin
desplegar, solo comparando resultados) y luego se hace el corte.

## Paso 4 — API / backend (fase 2 del producto)

Separado del almacén analítico: **Cloudflare Workers + D1** para los
datos de la app (cuentas, seguimiento de postulaciones, newsletter).
D1 es SQLite; DuckDB queda para analítica. No mezclar: la app escribe
en D1, el análisis lee de DuckDB. Detalle en `docs/VISION_FUTURA.md`.

## Secuencia (enero–febrero)

1. **Semana 1:** DuckDB + `load_duckdb.py` + `export_json.py` +
   prueba de paridad en verde.
2. **Semana 2:** dbt silver/gold + tests.
3. **Semana 3:** DAG Prefect en modo sombra.
4. **Semana 4:** corte (el DAG despliega) + monitoreo.
5. **Semana 5:** diseño de la API (Workers + D1).

## Decisiones abiertas (para Cassiel al empezar la fase)

- DuckDB primero (propuesto) o Postgres desde el inicio.
- Prefect Cloud (gratis) o autoalojado en su servidor.
- D1 para la app o un backend externo.

## Riesgos

- La migración no debe cambiar ni una cifra del sitio: la prueba de
  paridad es el candado.
- dbt y Prefect son dependencias nuevas: se justifican por separado y
  se documentan en `docs/ARCHITECTURE.md` cuando se adopten.

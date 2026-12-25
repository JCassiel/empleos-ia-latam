# Plan editorial diario — Noticias y blog de TrabajaIA

Estrategia editorial y flujo diario seguro para publicar noticias y guías útiles orientadas a **Google Discover** en [TrabajaIA](/noticias/), sin inventar datos ni publicar sin verificación humana.

## 1. Pilares de contenido

Publicamos piezas positivas, prácticas y verificables en seis categorías:

| Categoría (slug) | Enfoque |
| --- | --- |
| Trabajo y empleo (`trabajo-y-empleo`) | Tendencias laborales, trabajo remoto, contrataciones reales y oportunidades en LATAM |
| Mejorar en el trabajo (`mejorar-en-el-trabajo`) | Hábitos, comunicación, productividad y habilidades transferibles |
| Herramientas e IA (`herramientas-ia`) | Nuevas herramientas, flujos de IA y tecnologías aplicadas al trabajo diario |
| Carreras del futuro (`carreras-del-futuro`) | Nuevos roles, reconversión profesional y demanda de habilidades |
| Educación (`educacion`) | Cursos, certificaciones y recursos de aprendizaje verificados |
| Búsqueda de empleo (`busqueda-de-empleo`) | CV, entrevistas, postulación y cómo facilitar la búsqueda de trabajo |

## 2. Flujo diario (Gemini redacta → Manolo verifica → se publica)

**Regla de oro:** nada se publica automáticamente. Todo artículo nace como borrador en `data/noticias/drafts/` y el build (`scripts/build.py`) ignora cualquier archivo que no esté en `data/noticias/` con los tres campos de aprobación completos:

```yaml
status: published
approved_by: "Manolo"
approved_at: "YYYY-MM-DD"
```

### Paso 1: Borrador (Gemini)
Crear un nuevo borrador usando el script draft-only (nunca publica ni toca `site/`):

```bash
python3 scripts/new_noticia_draft.py \
  --slug mi-tema-ejemplo \
  --title "Título claro y verificable sin clickbait" \
  --category herramientas-ia
```

Gemini completa el borrador en `data/noticias/drafts/YYYY-MM-DD-mi-tema-ejemplo.md` siguiendo:
- Resumen **«En corto»** con 2 a 4 viñetas accionables al inicio.
- Cita de **fuentes primarias o confiables** con URL exacta y fecha de publicación/consulta.
- Separación explícita entre **hechos verificados** y **opinión o recomendación editorial**.
- **Cero cifras inventadas:** no inventar estadísticas, porcentajes, citas, fechas, salarios, vacantes ni resultados. Si un dato no puede verificarse en una fuente citada, se omite.
- Titular fuerte pero preciso (sin clickbait, exageraciones ni promesas engañosas para Discover).

### Paso 2: Verificación y aprobación (Manolo)
Manolo revisa el borrador con el **checklist de verificación**:

- [ ] **Fuentes primarias:** cada afirmación factual tiene una fuente confiable con enlace y fecha.
- [ ] **Cifras y fechas:** todos los números, porcentajes, salarios y fechas coinciden textualmente con la fuente citada; lo no verificable se eliminó.
- [ ] **Enlaces:** todos los enlaces abren correctamente y no son rotos ni engañosos.
- [ ] **Portada 1600×900:** imagen real con derechos de uso confirmados, `alt` descriptivo, `caption` y `credit`.
- [ ] **SEO / Discover:** `title`, `description`, `slug`, `category`, `en_corto`, `date` y `updated` completos y precisos (sin clickbait).
- [ ] **Hechos vs. opinión:** los consejos editoriales están claramente distinguidos de los hechos reportados.
- [ ] **Divulgación de referidos:** si `referral_id` está configurado, confirmar que existe en `data/noticias_referrals.json`, tiene `enabled: true`, URL real aprobada con `https://` y que el aviso de comisión está activo (`rel="sponsored nofollow noopener"`).

### Paso 3: Publicación
Solo cuando Manolo aprueba el artículo:
1. Mover el archivo de `data/noticias/drafts/` a `data/noticias/<slug>.md`.
2. Actualizar en el frontmatter: `status: published`, `approved_by: "Manolo"`, `approved_at: "YYYY-MM-DD"`.
3. Ejecutar `python3 scripts/build.py` y los tests `pytest tests/test_noticias.py`.
4. Confirmar el cambio en git y publicar siguiendo el flujo normal del repositorio.

## 3. Monetización segura por defecto (referidos/afiliados)

La configuración de referidos vive en `data/noticias_referrals.json`.
- Por defecto, todas las entradas tienen `"enabled": false` y `"url": ""` — **no se renderiza nada** en el sitio público ni se inventan URLs, precios, descuentos ni calificaciones.
- Cuando Manolo agregue un enlace real aprobado (`"enabled": true` y `"url": "https://..."`), el bloque se renderiza con:
  - Aviso claro en español indicando que TrabajaIA puede recibir una comisión sin costo extra para el lector.
  - Atributo `rel="sponsored nofollow noopener"` y `target="_blank"`.

## 4. Operación diaria, backlog y registro

Consulta [LOOP_EDITORIAL_DIARIO.md](LOOP_EDITORIAL_DIARIO.md) para el checklist operativo diario, el backlog priorizado de 32 temas y la tabla de registro del lote inicial publicado el 2026-12-25.


# Plataformas nuevas — investigación P2-1 (2 dic 2026)

Investigación para ampliar el directorio de 24 a 35 plataformas.
Regla: solo entran plataformas con datos reales verificados
(elegibilidad México, paga, link de aplicación). Nada inventado.

Fuentes principales: la propia web de cada plataforma, sus tableros
de empleo (Greenhouse, SmartRecruiters, Ashby) y los agregadores
AITraining.jobs / AITrainer.jobs (que leen los tableros cada hora).
Toda cifra de paga es la publicada por la plataforma o por su
tablero; cuando es de un tercero se dice.

## Verificadas y cargadas (11)

### Lote 1 — México confirmado (6)

| Plataforma | Paga | Evidencia México | Aplicar |
|---|---|---|---|
| SuperAnnotate (SME Careers) | $15–150 USD/hora según dominio (mediana $50) | Roles "Spanish Team Lead" y "Spanish Language Expert ($35/hora)" con ubicación "Remote — Mexico, Spain, The United States"; otros roles listan México entre los países elegibles | https://sme.careers |
| AfterQuery | $45–150 USD/hora típico (mediana $80) | Cassiel trabaja ahí desde México; la lista de exclusión de pago por Stripe no incluye a México | https://experts.afterquery.com/apply |
| Braintrust | $20–200 USD/hora según tarea | Rol "Advanced Coders - AI Training" con ubicación "Remote - India, Argentina, Mexico", $26–33/hora | https://www.usebraintrust.com/ai-training |
| OpenTrain | $12–50 USD/hora típico (mediana $20) | México entre los 52 países elegibles para pago por Stripe; un anuncio lista MX explícitamente | https://app.opentrain.ai |
| Innodata | $15 USD/hora (Generative AI Associate) | Roles específicos para México (AI Trainer – Spanish, Mexico; AI Linguistic Content Specialist Spanish–Mexico); el rol Generative AI Associate dice "open only to people based in Remote - New Mexico and Mexico". Cassiel aplicó el 2 dic 2026 al rol Spanish Cultural Prompt Evaluator – Mexico | https://job-boards.greenhouse.io/innodatainc |
| Prolific | Desde $8 USD/hora por estudio (mínimo por hora estimada; recomendado $12) | México en la lista oficial de 52 países admitidos para participantes | https://app.prolific.com |

### Lote 2 — México confirmado (3) + sin confirmar (2)

| Plataforma | Paga | Evidencia México | Aplicar |
|---|---|---|---|
| EliteBrain | $40–90 USD/hora (finanzas y contabilidad); banca de inversión $120–150 | "Candidates from all countries are welcome to apply"; además hay un rol "Medical Doctor / Physician (Mexico Only)" | https://jobs.smartrecruiters.com/ELITEBRAIN/744000157682009-finance-accounting-expert-ai-training-projects-100-remote |
| Fleet AI | $100–200 USD/hora según dominio (ML desde $100; finanzas/consultoría $150) | Sus roles de finanzas, consultoría y ML dicen "100% remote: you can work from anywhere in the world". OJO: hay reportes de contratistas con horas no pagadas en 2026 — se anota en la ficha | https://fleetai.com/careers |
| Babel Audio | $17.50–150 USD por hora de audio según proyecto | El rol de transcripción en inglés dice "you can work from any country except Argentina, Azerbaijan, Cameroon, United Kingdom, Türkiye and Venezuela" (México no excluido); hay roles de voz en español | https://dashboard.babel.audio |
| Workbolt | $20–150 USD/hora típico; redes de talento $50–250 | SIN CONFIRMAR: "Open worldwide, but many projects are limited to one country or accent (US, Canada, UK)"; 55% de sus roles no nombran país ("Worldwide (presumed)") | https://workbolt.ai/signup |
| IXO (IXO Labs) | $30–500 USD/hora según dominio y complejidad | SIN CONFIRMAR: la web dice "Experts from 70+ countries" pero ningún rol verificado nombra a México | https://ixolabs.ai |

Workbolt e IXO entran con `mexico_eligible: "unverified"` (valor que
ya usa el esquema; Begun y Aligned Labs lo usan igual) y con la
advertencia en sus notas. No se les inventa elegibilidad.

## Descartadas en esta ronda (no entran)

- **Vals AI** — su único rol para expertos externos (Child &
  Adolescent Physician, $100–150/hora) ya no existe: el anuncio
  daba 404 el 25 nov 2026 y su tablero Ashby solo lista 5 empleos
  de personal a tiempo completo. Además pedía MD/DO/PhD en
  psiquiatría infantil. Sin rol abierto para colaboradores.
- **Perle Labs** — la vía principal (app Perle Labs) paga en
  puntos que se canjean por el token cripto $PRL (caído ~84% desde
  su máximo de ago 2026; sin conversión publicada para la Season 2),
  no en efectivo. Los gigs con pago en efectivo no publican tarifa
  antes de aplicar. No encaja con la promesa del sitio de paga
  transparente en USD/hora. Se re-evalúa si publica tarifas.
- **Welo Data** — rol Generative AI Analyst Spanish (Mexico) a
  $4.80 USD/hora, por debajo incluso del piso laxo del sitio
  ($6/hora). No entra.
- **DATAmundi** — en espera. Paga declarada por la plataforma:
  ~$10/hora de grabación, $10–12/hora de transcripción; el
  mediano de $80/hora que reporta un agregador viene de solo 2
  roles y no cuadra con la tarifa declarada. Elegibilidad por
  proyecto y por idioma, sin ningún rol verificado para México.
  No se carga hasta verificar un rol concreto para México y su
  tarifa. Registro: freelancer.datamundi.space / datamundi.ai.

## Referidos (para P2-3, bloqueado — sesiones de Cassiel)

Ninguna de las 11 entra con link de referido: no se inventa ninguno.
Programas que existen y habría que cargar cuando Cassiel dé acceso:

- Babel Audio: programa de referidos con bono de $25 tras la
  primera hora de trabajo pagado (según AITraining.jobs).
- SuperAnnotate, AfterQuery, Braintrust, OpenTrain, Innodata,
  Prolific, EliteBrain, Fleet AI, Workbolt, IXO: sin programa
  de referidos confirmado en esta investigación.

## Qué cambió en el sitio

- `data/platforms.json`: 24 → 30 (lote 1) → 35 (lote 2).
- Dos guías mencionaban "las 24 plataformas": se actualizó el
  número en cada lote (`data/posts/que-es-el-entrenamiento-de-ia-y-cuanto-se-gana.md`
  y `data/posts/como-es-la-entrevista-de-alignerr.md`).
- Cada plataforma nueva genera su ficha en `/plataformas/<id>/`
  (11 páginas nuevas: 82 → 93).

# Programas de referidos — TrabajaIA

> **Borrador de investigación — 1 de diciembre de 2026.**
> Objetivo: que el dueño (Jesus Cassiel Roman Martinez) pueda sacar sus propios links de
> referido de cada plataforma y luego llenar el campo `referral_url` en
> `data/platforms.json`. Este documento es solo investigación web: **no se inició sesión
> en ninguna cuenta ni se contactó a nadie**. Los montos y condiciones son los publicados
> por cada plataforma o reportados por fuentes secundarias; donde la fuente no es oficial
> se indica. **Verificar siempre dentro de la propia cuenta antes de publicar un link.**

## Cómo usar este documento

1. Entra a la cuenta de la plataforma y busca la sección indicada en "Dónde está el link".
2. Copia tu link personal (o código) y guárdalo.
3. Cuando tengas los links, se llena `referral_url` en `data/platforms.json`, se reconstruye
   el sitio y se despliega. El botón "Aplicar" pasará a usar el link de referido.
4. **Advertencia:** algunos programas prohíben la promoción masiva/indiscriminada
   (Meridial lo dice en sus términos). El sitio debe avisar que algunos enlaces son de
   referido, como hacen Humans Wanted y AITraining.jobs ("algunos enlaces son de
   referido; no cambia lo que te pagan").

## Tabla resumen

| Plataforma | ¿Tiene programa? | Paga por referido | Dónde está el link | Notas |
|---|---|---|---|---|
| Mercor | ✅ Sí | 20% de lo que gane el referido (tope 4× su tarifa/hora); rango anunciado $250–$15,000 | Work Platform → sección Referral, o sección de referidos de cada vacante (icono copiar) | **CARGADO 1 dic 2026 (link general; código 6b1f8df6-9521-4b9c-a742-4ca42c8847c1; verificado en navegador, conserva los parámetros).** Cuenta activa; el referido debe ser contratado y trabajar; verificación de ID antes del pago; pagos mié. y vie. 12:00 PM PST |
| DataAnnotation | ❓ Sin confirmar | Fuentes contradictorias: 20% hasta $3,000/persona, o bono de $55 | En la app (app.dataannotation.tech) | Hay links de referido en la app, pero no hay programa público claro; verificar dentro de la cuenta |
| Alignerr | ✅ Sí | $150 total: $25 al registrarse el referido + $125 tras 10 h trabajadas | Dashboard → página "Refer & earn" (app.alignerr.com/referrals) | Disparador simple y claro |
| Handshake | ✅ Sí, con restricción | 10% de la tarifa/hora del referido en su primer proyecto, por hora; tope 40 h; ventana de 6 meses | Dashboard → página Referrals, botón "Copy referral link" (también links por rol) | **El referidor debe ser Fellow activo en EE. UU., India o Canadá — Cassiel está en México y podría NO calificar** |
| Turing | ✅ Sí | $150–$1,000 por referido (monto por vacante, visible en la tarjeta del empleo) | work.turing.com/jobs → "Share & Earn" (arriba a la derecha) → Referrals Dashboard; o botón Share en cada vacante elegible | Requiere configurar perfil de referido (aceptar términos, 2FA, verificación de ID, datos fiscales, método de pago); el referido debe ser contratado + completar 10 h |
| micro1 | ✅ Sí | Hasta $3,000 por referido exitoso (varía por vacante, se muestra en cada anuncio) | refer.micro1.ai | **Cualquiera puede referir, no hace falta ser experto certificado**; el referido debe ser seleccionado + completar 10 h en 3 meses; sin tope |
| Mindrift | ✅ Sí (varía por campaña) | Según campaña: $7 por la primera hora de video aprobada, $30 tras 10 h de tareas, o % por campaña | Página de cada campaña / función de referidos de la plataforma | Términos oficiales del 19 nov 2026 en mindrift.ai/legal/referral |
| Lilt | ❌ No (programa general) | — | — | No hay programa de referido para contribuidores; solo un rol "Community Lead" (por invitación) para 5 idiomas que NO incluyen español |
| Meridial (Invisible) | ✅ Sí (por proyecto) | Ej. $25 USD cuando el referido completa las 10 tareas; o tarifa por 10 h facturables en 90 días | Link de invitación único en la página de cada proyecto | Sin programa público general; términos restringen la promoción masiva |
| Surge AI | ❌ No | — | — | Sin programa público para contribuidores; el "Surge Affiliate" que aparece es otra empresa |
| Terac | ✅ Sí | 20% de lo que Terac pague al referido, tope $1,000 por persona, sin límite de referidos | terac.com/me/referrals ("Share your link") o sección "Refer & earn" de cada oportunidad | **CARGADO 1 dic 2026 (link general; despliegue 6b4b4586, commit 234f737).** Cualquier experto con cuenta puede participar, no hace falta haber completado trabajo; la comisión se retiene hasta que el referido verifica su ID |
| Begun (Ethos) | ✅ Sí | 20% de la primera oportunidad pagada del referido, hasta $7,500 extra/mes (según captura de la página, no oficial) | Cuenta → página "My Referrals" (agent.askethos.com) | Ethos se renombró Begun el 24 nov 2026; monto de fuente no oficial, verificar |
| Aligned Labs | ❌ No | — | — | Sin programa público para contribuidores; el "Aligned Ambassador Program" es de otra empresa (Aligned, consultora) |
| Claru | ✅ Sí (por proyecto) | Proyecto Residential Americas V2: $5 + $0.25 por hora aprobada del referido en sus primeros 365 días; máx. $2,000 por referido | Parte superior de la página Rewards ("Refer a collector") | Varía por proyecto; hay reportes de que las ganancias por referido se pusieron en cero tras los cambios de pago de sep 2026 |
| RemoExperts (REX) | ✅ Sí (monto no publicado) | No publicado oficialmente; reportes de trabajadores: $100 por referido que pasó | Botón "Refer & Earn" en cada vacante; conteo en la pestaña Earnings | **Fiabilidad dudosa:** reportes de bonos desaparecidos desde ene 2026 y pagos atrasados |
| AnyoneAI | ✅ Sí | $100 fijos por experto referido | anyoneai.com/refer | **CARGADO 1 dic 2026 (link general; despliegue 542a64a9, commit 5a79f45).** El referido debe registrarse, ser aceptado en un proyecto y llegar a $1,000 en tareas pagadas; pago en 30 días por PayPal/Wise; sin tope. Confirmado en anyoneai.com/refer |
| Appen | ✅ Sí (por proyecto) | $20–$25 típicos por referido (ej. Project Morava $20, tope $2,900; $25 tras 150 h pagadas según fuentes antiguas) | Formularios de referido de cada proyecto en CrowdGen, o código/link personal enviado por correo | Sin programa fijo a nivel de plataforma; varía por proyecto |
| DataForce (TransPerfect) | ✅ Sí (por estudio) | $7–$45 USD por estudio (ej. $20 audio turco, $45 Viola Bergen, $25 hebreo) | Compartir el link de registro del estudio; el referido elige "Referral" y da tu nombre completo + correo | No es un link personal: la atribución es por nombre + correo; la mayoría son estudios de voz presenciales — relevancia limitada para roles remotos de IA |
| OneForma | ✅ Sí (por proyecto) | $10–$100 según proyecto (ej. Search Engine Evaluator $100; Project Motto $25 por líder referido; Nexa $10) | Formularios de referido por proyecto (oneforma.aidaform.com) o encuestas dentro de my.oneforma.com | Sin link único de plataforma; revisar la página de cada proyecto activo |
| Lionbridge | ❓ Sin confirmar | Indicios de $20 por persona referida que complete el estudio | No localizado; verificar en la cuenta y en las instrucciones de cada proyecto activo | El "Referral Bonus" de sus vacantes es para empleados internos, no para contribuidores de tareas de IA |
| Rise Data Labs | ❌ No (aún) | — | — | **Programa anunciado pero no abierto:** su FAQ dice que recompensará a ambos cuando el referido sea aprobado y complete 20 h; los términos finales se compartirán al abrirlo. Vale la pena vigilarlo |
| Outlier | ✅ Sí | $25–$200 por referido según la especialidad, máx. $300 (reportes antiguos hasta $500) | Dashboard del contribuidor → sección de referidos (link tipo app.outlier.ai/expert/referrals/link/…) | **El link se desbloquea solo tras completar 40 h pagadas**; el monto oficial no está publicado, solo en el dashboard |
| TELUS Digital AI Community | ✅ Sí (por estudio, monto sin confirmar) | Monto no publicado en los anuncios | Al aplicar: el referido pone los datos del referidor en "How did you find out about this research study?"; el referidor puede proponer candidatos en "Would you like to refer anyone?" | Sin programa público general; el bono existe por estudio (vigente desde 10 dic 2025); el referidor debe tener cuenta en la plataforma. El programa de $500 es solo para empleados, no para la AI Community |
| RWS TrainAI | ❌ No | — | — | Ningún programa de referido en la página de la comunidad ni en las vacantes |

**Totales: 17 con programa ✅ · 5 sin programa ❌ · 2 sin confirmar ❓ (de 24 plataformas).**

---

## Detalle por plataforma

### 1. Mercor — ✅ Sí

- **Paga:** 20% de las ganancias elegibles del referido, con tope de 4× su tarifa por hora
  (en contratos por hora). Rango anunciado por Mercor: **$250–$15,000 por referido**.
- **Dónde está el link:** en la Work Platform, sección **Referral**; también hay una sección
  de referidos en cada vacante (icono de copiar). El link contiene un parámetro
  `referralCode`. **CARGADO 1 dic 2026:** link general `https://work.mercor.com?referralCode=6b1f8df6-9521-4b9c-a742-4ca42c8847c1&utm_campaign=platform&utm_medium=direct&utm_source=referral` (verificado en el navegador: carga y conserva los parámetros; despliegue 8958a061, commit ca38000). Los links por vacante quedan pendientes (la caja de referido sí se mostró en al menos un rol).
- **Requisitos:** cuenta activa única; el referido debe ser nuevo, entrar por el link, ser
  contratado y trabajar. Verificación de identidad antes del pago.
- **Pago:** miércoles y viernes a las 12:00 PM PST.
- **Fuentes:** talent.docs.mercor.com (vía datapacts); aiworkexpert.com/blog/mercor-referral-program;
  intercom.help/kingstontown (artículos del programa).

### 2. DataAnnotation — ❓ Sin confirmar

- **Paga:** fuentes contradictorias. Algunas (projecthire.ai, aitrainingpay.com citando el
  FAQ) dicen **20% de las ganancias aprobadas, hasta $3,000 por persona, hasta 10
  referidos/día y 100 en total**, con verificación de ID antes del pago. Otras
  (datapacts, aitrainerscout, aiworkexpert) dicen que no hay programa público en el sitio.
  Un reporte de un trabajador (trainearn.ai, oct 2026) menciona un bono de referido de
  **$55** cuyo requisito cambió de 7 a 20 tareas.
- **Dónde está el link:** existen links de referido dentro de la app
  (app.dataannotation.tech), pero no hay una página pública del programa.
- **Acción:** verificar dentro de su cuenta (él ya tiene cuenta creada).
- **Fuentes:** projecthire.ai; aitrainingpay.com; datapacts; aitrainerscout; aiworkexpert;
  trainearn.ai.

### 3. Alignerr — ✅ Sí

- **Estado: ✅ CARGADO 1 dic 2026** (despliegue 3772b718, commit de40c67; verificado en vivo: el botón "Aplicar" de /plataformas/alignerr apunta al link, 2 ocurrencias).
- **Link cargado (por vacante, Senior Software Engineer — AI Evaluation & Benchmarks, $80–100/h):** `https://app.alignerr.com/signin?referral-code=fd383f23-61a0-4ecd-941b-db3864bce3d6&program=b7f918c0-4ef7-11f1-9dec-3d76718b1a77&referralJobId=952ca34f-ddf2-4cbf-8ac2-bdc3750f628c`
- **Cómo se obtuvo:** Cassiel calificó como "Qualified" en Spanish Workspace Evaluator el 1 dic 2026 (entrevista con Zara hecha por él mismo ese día; onboarding completo + Stripe listo). Eso desbloqueó /referrals. Alignerr NO muestra un link general como texto: solo botones "Copy link" por vacante. El navegador copió el link pero no pudo leer el portapapeles; Manolo lo leyó con control directo de la Mac de Cassiel (pegado en la barra de direcciones de Chrome) y verificó que carga la página real de registro de Alignerr.
- **Paga (según investigación previa):** **$150 en total: $25 cuando el referido se registra + $125 después de que trabaje 10 horas.**
- **⚠️ Discrepancia de términos (1 dic 2026, página en vivo):** /referrals muestra "Project referrals" para "CC-Agentic-Coding-Taiga" con **"Earn 20% of earnings · up to $300 per referral"**, distinto de los $150 fijos de las fuentes secundarias. La página en vivo manda; el esquema exacto por referido se confirma cuando caiga el primer pago.
- **Pendiente:** existe un SEGUNDO link por vacante (Senior Software Engineer — Agentic Coding) detrás de su propio botón "Copy link" — no cargado; solo hace falta si esa vacante se publica como rol en el sitio.
- **Dónde está el link:** dashboard → página **"Refer & earn"** (app.alignerr.com/referrals,
  requiere iniciar sesión).
- **Requisitos:** cuenta activa; el referido debe registrarse por el link y completar
  10 horas de trabajo.
- **Fuentes:** trainearn.ai; aigigjobs.com; aiworkexpert.com.

### 4. Handshake — ✅ Sí, con restricción importante

- **Paga:** **10% de la tarifa por hora del referido en su primer proyecto aceptado, por
  hora trabajada; tope de 40 horas; ventana de ganancias de 6 meses.** Los pagos se
  desbloquean tras 10 horas pagadas de producción y se pagan semanalmente.
- **Dónde está el link:** botón **"Copy referral link"** en la parte superior de la página
  Referrals del dashboard; también hay links específicos por rol.
- **⚠️ Restricción clave:** el referidor debe ser un **Fellow activo con base en EE. UU.,
  India o Canadá. Cassiel está en México, por lo que podría NO calificar como referidor.**
  El referido sí puede estar en cualquier país donde el Fellowship esté disponible.
- **Acción:** verificar en su cuenta si el botón de referido aparece y si México califica.
- **Fuente oficial:** support.joinhandshake.com — artículo del centro de ayuda "Referring
  someone to the Handshake AI Fellowship".

### 5. Turing — ✅ Sí

- **Paga:** **$150–$1,000 por referido**; el monto se muestra en cada tarjeta de empleo.
- **Dónde está el link:** iniciar sesión en work.turing.com/jobs → **"Share & Earn"**
  (arriba a la derecha) → Referrals Dashboard. También se puede compartir una vacante
  con el botón Share de las tarjetas elegibles.
- **Requisitos:** configurar el perfil de referido (pasos secuenciales: aceptar términos,
  2FA con Google Authenticator, verificación de ID, datos fiscales, método de pago).
  El referido debe ser contratado y completar **10 horas de trabajo**.
- **Pago:** las recompensas van a la Turing Wallet (Airwallex); se retira en
  Workspace > Payments.
- **Fuentes:** help.turing.com — artículos "How do I refer someone" y "Status of my referrals".

### 6. micro1 — ✅ Sí

- **Paga:** **hasta $3,000 por referido exitoso** (monto fijo, varía por vacante y se muestra
  en cada anuncio). Sin tope de referidos.
- **Dónde está el link:** **refer.micro1.ai**.
- **Estado: ✅ CARGADO EN EL SITIO 1 dic 2026** (despliegue cbb142c1, commit 7188b33): el botón "Aplicar" de /plataformas/micro1 apunta al link de referido de Cassiel. Nota de verificación: el link devuelve 404 por curl (la ruta es de una SPA) pero carga bien en navegador — la página muestra "Jesus invited you to apply for these roles".
- **Requisitos:** el referido debe ser seleccionado y completar **10 horas de trabajo en
  3 meses**. **Cualquiera puede referir — no hace falta ser experto certificado.**
- **Pago:** a la billetera de micro1, retirable en cualquier momento.
- **Nota:** existe además un programa separado de referidos de empresas (hasta $50k–$75k
  por empresa) que no aplica al sitio de empleos.
- **Fuentes:** aitrainerscout.com; aigigjobs.com; micro1.ai/company-referral.

### 7. Mindrift — ✅ Sí (varía por campaña)

- **Paga:** la fija cada campaña (monto fijo o % de participación), visible en la página
  de la campaña. Ejemplos: **$7** cuando el referido se une y entrega su primera hora de
  video aprobada (centro de ayuda); **$30** únicos por referido tras 10 horas de tareas,
  pagados en 30 días (campaña Writers, vía referral-factory).
- **Dónde está el link:** página de cada campaña / función de referidos de la plataforma.
- **Términos oficiales:** "Toloka Platforms Referral Program Terms", publicados el
  19 nov 2026 en mindrift.ai/legal/referral.
- **Nota:** algunos directorios no encontraban programa publicado al 15 nov 2026, antes
  de que salieran los términos oficiales.
- **Fuentes:** mindrift.ai/legal/referral; centro de ayuda de Mindrift; referral-factory.

### 8. Lilt — ❌ No (programa general)

- No hay programa de referido de autoservicio para contribuidores.
- Sí existe un rol **"Community Lead"** (por invitación) para hablantes de balochi,
  guaraní, luxemburgués, turcomano y uigur: bono por cada hablante que complete trabajo
  aprobado + bono de crecimiento tras 10 referidos activos. El monto no es público
  (está en el acuerdo). **El español no está incluido.**
- No usable para el sitio.
- **Fuentes:** búsqueda web (aiworkexpert, páginas de Lilt) — sin programa público
  encontrado.

### 9. Meridial (Invisible Technologies) — ✅ Sí (por proyecto)

- **Paga:** por proyecto. Ejemplo: **$25 USD cuando el referido completa las 10 tareas**
  (anuncio en RemoWork). projecthire.ai: puede pagar una tarifa cuando un nuevo
  participante entra por un link elegible y completa **10 horas facturables en 90 días**.
- **Dónde está el link:** se genera un **link de invitación único en la página de cada
  proyecto**. No hay programa público en el FAQ ni en las páginas de registro.
- **⚠️ Restricción:** los términos restringen la promoción masiva/indiscriminada —
  cuidado con cómo se publican los links en el sitio.
- **Acción:** verificar dentro de su cuenta (él ya aplicó a 6 roles en Meridial).
- **Fuentes:** RemoWork (anuncio de proyecto); projecthire.ai.

### 10. Surge AI — ❌ No

- No se encontró programa público de referidos para contribuidores (aiworkexpert,
  aitrainerscout, applied-clinical-judgement, datapacts). Circula una cifra de "$20"
  sin verificar.
- El "Surge Affiliate" que aparece en búsquedas es otra empresa (Surge Freelancing
  Marketplace, cursos en Filipinas). Surge AI está relacionada con DataAnnotation
  (Surge Labs).
- **Fuentes:** aiworkexpert; aitrainerscout; datapacts.

### 11. Terac — ✅ Sí

- **Paga:** **20% de lo que Terac pague al referido, tope de $1,000 por persona, sin
  límite de referidos.** Algunas oportunidades anuncian montos mayores.
- **Dónde está el link:** **terac.com/me/referrals** ("Share your link") o la sección
  "Refer & earn" de cada oportunidad.
- **Requisitos:** **cualquier experto con cuenta de Terac puede participar — no hace
  falta haber completado trabajo.** La comisión se retiene hasta que el referido
  verifica su ID.
- **Fuente oficial:** terac.com/docs/experts/policies/referral-policy.
- **Nota:** **CARGADO 1 dic 2026:** link general `https://terac.com/refer/24a8f6c7` (despliegue 6b4b4586, commit 234f737; ambos links devuelven 200). El link general no se pudo crear hasta que Cassiel completó la verificación de teléfono en terac.com/join — eso desbloqueó también los links por estudio. Link por estudio de ejemplo: `https://terac.com/refer/cf3848ca` (Data Annotators: Paid Tasks for AI Model Training, $8/hora para el referido); cada estudio tiene su propio código. No hay rol de Terac en roles.json, así que el link por estudio queda aquí registrado hasta que el rol se agregue al sitio.

### 12. Begun (Ethos) — ✅ Sí

- **Paga:** el referidor gana **20% de la primera oportunidad pagada del referido,
  hasta $7,500 extra por mes** (según una captura de Facebook de la página real,
  21 nov 2026 — **no es una página oficial, tomar con cautela**).
- **Dónde está el link:** cuenta → página **"My Referrals"** (agent.askethos.com).
  Existen links de invitación con identificador de referido (confirmado por
  referral.is).
- **Flujo:** compartir el link → se registran → completan su primer proyecto → comisión.
- **Nota:** Ethos se renombró a **Begun el 24 nov 2026**. Los resultados de "Ethos" de
  cripto/DeFi y de veterinaria son otras empresas — ignorar.
- **Fuentes:** captura de la página "My Referrals" (Facebook, 21 nov 2026);
  referral.is; begun.com / agent.askethos.com.

### 13. Aligned Labs — ❌ No (programa público para contribuidores)

- No se encontró programa público de referidos (aiworkexpert).
- Los resultados de "Aligned Ambassador Program" son de otra empresa (Aligned,
  consultora tecnológica — alignedpartners.org, etc.), no de Aligned Labs
  (alignedlabs.com / alignedhq.ai).
- **Fuentes:** aiworkexpert; búsqueda web.

### 14. Claru — ✅ Sí (por proyecto)

- **Paga:** varía por proyecto. Proyecto **Residential Americas V2**: el referido debe
  llegar a **10 horas aprobadas en 365 días**; bono de **$5 + $0.25 por hora aprobada**
  durante los primeros 365 días del referido; **máx. $2,000 por referido**. Hay que
  seguir activo cuando el referido llegue a las 10 h o se pierde el bono de $5.
- **Dónde está el link:** programa **"Refer a collector"** en la parte superior de la
  página **Rewards** (con seguimiento del progreso ahí mismo). El registro acepta
  códigos de referido (app.claru.ai/signup?ref=...).
- **Términos oficiales:** "Referral & Affiliate Master Agreement" (ago 2026) en
  claru.ai/legal; centro de ayuda en help.claru.ai (actualizado 10 nov 2026).
- **⚠️ Precaución:** hay reportes de que las ganancias por referido se pusieron en cero
  tras los cambios de pago de septiembre de 2026.
- **Fuentes:** help.claru.ai; claru.ai/legal; reportes de usuarios.

### 15. RemoExperts (REX) — ✅ Sí (monto no publicado, fiabilidad dudosa)

- **Paga:** tanto el referidor como el referido ganan cuando el referido se registra,
  pasa los exámenes y verifica su ID. **Los montos no están publicados** (FAQ de REX,
  rex.zone/faqs). Reportes de trabajadores: **$100 por referido que pasó** (al inicio).
- **Dónde está el link:** botón **"Refer & Earn"** en cada vacante, que genera un link
  personalizado; el conteo de referidos está en la pestaña **Earnings**.
- **Pago:** junto con el pago mensual.
- **⚠️ Fiabilidad dudosa:** reportes de que las recompensas desaparecieron desde
  enero de 2026 y nunca se pagaron del todo; también hay reportes de atrasos en pagos.
- **Fuentes:** rex.zone/faqs; reportes de trabajadores (foros y reseñas).

### 16. AnyoneAI — ✅ Sí

- **Paga:** **$100 fijos por experto referido**, una vez que se registra por el link, es
  aceptado en un proyecto y llega a **$1,000 en tareas pagadas**. Pago en 30 días por
  PayPal/Wise. Sin tope.
- **Dónde está el link:** **anyoneai.com/refer**. **CARGADO 1 dic 2026:** link general `https://jobs.anyoneai.com/?via=jesus-cassiel` (despliegue 542a64a9, commit 5a79f45; verificado 200 por curl y botón en vivo; el link abre el tablero de empleos con 230 vacantes). Se obtuvo registrándose en el programa de referidos con su nombre y correo (jcasielromanmartinez@gmail.com) — el link apareció de inmediato, sin espera de aprobación. No hay links por vacante, solo este general.
- **✅ Confirmado en la página oficial (1 dic 2026):** $100 fijos por referido, sin tope; se paga cuando el referido es aceptado en un proyecto y llega a $1,000 en ganancias pagadas acumuladas.
- **Fuentes:** aiworkexpert (verificado 15 nov 2026); trainearn.ai.

### 17. Appen — ✅ Sí (por proyecto, no programa fijo)

- No hay programa fijo a nivel de plataforma en la página de CrowdGen, el FAQ ni los
  términos.
- **Por proyecto:** las páginas de referido de cada proyecto publican su propio bono.
  Ejemplos: **Project Morava $20 por referido calificado (tope $2,900 por referidor,
  fecha límite sep 2026)**; **Project Jigglypuff** (monto no publicado; requiere 5 horas
  de trabajo de calidad en 2 semanas desde la aceptación). Fuentes antiguas
  (aigigjobs, invitation.codes) reportan **$25 por referido tras 150 horas de trabajo
  pagado** — posiblemente un programa heredado de Appen Connect, sin verificar.
- **Mecanismo:** se envía el nombre + correo del amigo en el formulario del proyecto,
  o un código/link personal enviado por correo a los participantes.
- **Acción:** revisar los proyectos activos en crowdgen.com.
- **Fuentes:** páginas de proyectos de Appen/CrowdGen; aigigjobs; invitation.codes.

### 18. DataForce (TransPerfect) — ✅ Sí (por estudio)

- No hay programa a nivel de plataforma; **cada estudio tiene su propio bono**.
- **Paga:** **$7–$45 USD por estudio** según el estudio (ej. $20 audio turco, $45 Viola
  Bergen, $30 Viola Oslo/árabe, $7 panyabí/tamil, $25 hebreo Kipper).
- **Mecanismo:** compartir el link de registro del estudio; el referido selecciona
  **"Referral"** cuando le preguntan cómo se enteró y debe dar el **nombre completo +
  correo del referidor**. No hay link personal.
- **Dónde:** cada estudio en dataforcecommunity.transperfect.com tiene una sección
  "Referral bonus program". Contacto: DataForce.Sourcing@transperfect.com.
- **Nota:** la mayoría son estudios de voz presenciales — relevancia limitada para los
  roles remotos de entrenamiento de IA del sitio. El lado SME/creación de tareas
  (community.transperfect.com/jobs) no tiene información de referidos.
- **Fuentes:** dataforcecommunity.transperfect.com (páginas de estudios).

### 19. OneForma — ✅ Sí (por proyecto)

- No hay un link único a nivel de plataforma; **los bonos son por proyecto**.
- **Paga:** **$10–$100 según el proyecto.** Ejemplos: anuncio de **Search Engine
  Evaluator: "NEW REFERRAL BONUS!! Recommend your friends and win extra $100 if they
  are successful!"** (detalles en el portal de OneForma, survey_id=129); **Project
  Motto: +$25 por cada nuevo líder de grupo referido** (con formulario de referido);
  **Clip Project: $25 por participante exitoso** (formulario en
  oneforma.aidaform.com); **proyecto Nexa: $10 por referido exitoso** (formulario).
- **Mecanismo:** formularios de referido (aidaform) o encuestas dentro de
  my.oneforma.com.
- **Acción:** revisar la página de cada proyecto activo; su cuenta de OneForma ya existe.
- **Fuentes:** oneforma.com/join/motto (página oficial del proyecto);
  studentjob.co.uk (anuncio Search Engine Evaluator);
  workersonboard.com; hbcuconnect.com; internshala.com (proyecto Nexa).

### 20. Lionbridge — ❓ Sin confirmar

- No se encontró programa oficial de referidos para contribuidores en el sitio de
  Lionbridge. El "Referral Bonus" que aparece en sus vacantes es para **empleados
  internos** (puestos de tiempo completo), no para el grupo de contribuidores de
  tareas de IA.
- **Indicio:** un espejo de bolsa de empleo de una tarea de IA de Lionbridge/TELUS
  menciona **"$20 bonus for each person you refer and completes the study"** — fuente
  de terceros, sin fecha clara.
- **Acción:** verificar dentro de su cuenta y en las instrucciones de cada proyecto
  activo (él tiene una solicitud de Lionbridge en curso).
- **Fuentes:** rexaraya.com (espejo de anuncio Lionbridge AI/TELUS); jobright.ai
  (anuncios de empleo Lionbridge).

### 21. Rise Data Labs — ❌ No (aún no disponible)

- **Programa anunciado pero no abierto.** Su FAQ oficial (experts.risedatalabs.com)
  dice: *"The referral program isn't available yet. The planned program would reward
  both of you after your referral is approved and completes 20 hours of work. We'll
  share the final terms when it opens."*
- **No hay link que sacar hoy**, pero vale la pena vigilarlo: cuando se abra, el
  disparador será aprobación del referido + 20 horas de trabajo, con recompensa para
  ambos.
- **Fuentes oficiales:** experts.risedatalabs.com (FAQ "Can I refer another expert?");
  aitraining.jobs/platforms/rise-data-labs (investigado 1 dic 2026).

### 22. Outlier — ✅ Sí

- **Paga:** según la especialidad del referido. Reportes de terceros (nov 2026):
  **$25–$200 por referido, máx. $300** — coding estándar: $25 al pasar onboarding +
  $50 tras 20 h; lenguajes de especialidad (Rust, C++, Go): $75 + $125; expertos de
  dominio (medicina, legal, finanzas): $100 + $200; matemáticas/avanzado: $50 + $100.
  Reportes más antiguos hablan de hasta $500. **El monto oficial no está publicado en
  las páginas públicas** — solo se ve en el dashboard.
- **Dónde está el link:** dashboard del contribuidor → sección de referidos. Formato
  del link: `app.outlier.ai/expert/referrals/link/<código>`. El FAQ oficial confirma
  que los referidos se hacen desde el dashboard tras crear la cuenta.
- **⚠️ Requisito clave: el link se desbloquea solo tras completar 40 horas de trabajo
  pagado.** Cassiel aún no está en Outlier, así que este es un camino más largo:
  primero registrarse, pasar el screening y trabajar 40 h.
- **⚠️ No auto-referirse:** Outlier marca por IP las auto-referencias con segunda
  cuenta y puede suspender ambas cuentas.
- **Fuentes:** hirefeed.co.in/blog/outlier-referral-bonus-2026; trainearn.ai/platforms/outlier;
  datapacts.com/human-data/outlier (revisado 9 nov 2026); aiworkexpert.com/platforms/outlier;
  referraldrop.com.

### 23. TELUS Digital AI Community — ✅ Sí (por estudio, monto sin confirmar)

- No hay programa público general en la página de carreras ni en los anuncios de la
  AI Community (aitrainerscout, revisado 15 oct 2026; aiworkexpert).
- **Pero existe bono de referido por estudio:** un anuncio de la AI Community
  (Motion Recording Project, Honolulu, vía Career.io) describe un bono vigente
  **desde el 10 dic 2025**: el referido pone los datos del referidor en la sección
  *"How did you find out about this research study?"* al aplicar; el referidor puede
  proponer candidatos en *"Would you like to refer anyone?"*; el referido debe
  completar la tarea; **el referidor debe tener cuenta en la plataforma TELUS Digital
  AI Community**; si varias personas refieren al mismo candidato, cobra la primera.
  El monto no aparece en el anuncio.
- **Pago:** vía Hyperwallet (requiere Tax Identification Number).
- **Nota:** el programa de referidos de **$500 en tarjeta de regalo** (El Salvador /
  Guatemala, puestos tech) es para **empleados** de TELUS Digital, no para la
  AI Community.
- **Fuentes:** career.io (anuncio Motion Recording Project, TELUS Digital AI Community);
  aitrainerscout.com/platforms/telus; aiworkexpert.com/blog/is-telus-digital-ai-legit.

### 24. RWS TrainAI — ❌ No

- No se encontró ningún programa de referido. aitrainerscout: *"None found. No referral
  program is described on RWS's TrainAI community page or in the live postings, and a
  third-party platform directory lists 'No referral or affiliate program found'."*
- aitraining.jobs (22 nov 2026): ni la página de la comunidad ni las vacantes en Lever
  nombran un programa de referido para trabajadores.
- **Fuentes:** aitrainerscout.com/platforms/rws; aitraining.jobs/platforms/rws-trainai.

---

## Prioridad — por dónde empezar

Ordenadas por lo que más pagan y lo más fácil de sacar. La idea: primero las que ya
tiene cuenta y pagan bien, luego las rápidas de verificar, y al final las que exigen
trabajar primero o son por proyecto.

### Nivel 1 — Sacar esta semana (cuenta activa + paga alta + link claro)

1. **micro1 — hasta $3,000 por referido.** Cualquiera puede referir (no hace falta ser
   experto certificado). Ir a refer.micro1.ai, copiar el link. Sin tope. El referido
   debe ser seleccionado + 10 h en 3 meses.
2. **Mercor — 20% de lo que gane el referido (tope 4× su tarifa/hora), $250–$15,000
   anunciados.** Ya tiene cuenta activa y varias postulaciones. Work Platform →
   sección Referral. Es el programa con más techo de todos.
3. **Terac — 20% hasta $1,000 por persona, sin límite.** Cualquier experto con cuenta
   puede referir, sin haber completado trabajo. terac.com/me/referrals. (Su cuenta
   existe; la verificación por SMS está pendiente, pero el link puede estar accesible.)
4. **Alignerr — $150 fijos ($25 al registrarse + $125 tras 10 h).** Dashboard → "Refer &
   earn" (app.alignerr.com/referrals). Disparador simple.
5. **AnyoneAI — $100 fijos.** anyoneai.com/refer. Confirmar el link ahí (la fuente es
   secundaria). El referido debe llegar a $1,000 en tareas pagadas; pago en 30 días
   por PayPal/Wise.

### Nivel 2 — Verificar y sacar (rápido, con una condición que confirmar)

6. **Turing — $150–$1,000 por referido.** Requiere configurar el perfil de referido
   (2FA, ID, datos fiscales, método de pago) y el referido debe ser contratado + 10 h.
   Más pasos, pero montos altos.
7. **Begun — 20% de la primera oportunidad pagada (hasta $7,500/mes según captura no
   oficial).** Cuenta → "My Referrals" (agent.askethos.com). Verificar el monto en la
   propia página antes de contar con él.
8. **Handshake — 10% por hora, tope 40 h.** ⚠️ Primero confirmar si un referidor en
   México califica: el programa oficial pide Fellow activo en EE. UU., India o Canadá.
   Si no califica, no perder tiempo.
9. **DataAnnotation — sin confirmar.** Verificar dentro de su cuenta (app.dataannotation.tech):
   si existe el programa del 20% hasta $3,000, es de los mejores; si no, se descarta.

### Nivel 3 — Por proyecto o estudio (revisar cada vez que haya un proyecto activo)

10. **OneForma — $10–$100 por proyecto.** Revisar la página de cada proyecto activo
    (formularios en oneforma.aidaform.com / encuestas en my.oneforma.com).
11. **Appen — $20–$25 por proyecto.** Revisar los proyectos activos en CrowdGen.
12. **DataForce — $7–$45 por estudio.** El referido debe poner tu nombre + correo al
    registrarse. Mayormente estudios presenciales de voz — útil solo si el estudio es
    remoto.
13. **Claru — hasta $2,000 por referido** (proyecto Residential Americas V2: $5 +
    $0.25/hora aprobada, máx. $2,000). Página Rewards → "Refer a collector". Ojo con
    los reportes de bonos puestos en cero.
14. **Meridial — ~$25 por proyecto** (o tarifa por 10 h en 90 días). Link único en la
    página de cada proyecto. Cuidado: prohíbe la promoción masiva.
15. **TELUS Digital AI Community — monto sin confirmar, por estudio.** Al aplicar, el
    referido pone tus datos en "How did you find out about this research study?".
16. **Lionbridge — sin confirmar.** Verificar en la cuenta y en cada proyecto activo;
    hay indicios de $20 por estudio completado.

### Nivel 4 — Más adelante (exigen trabajar primero o tienen dudas de fiabilidad)

17. **Outlier — $25–$300 por referido.** Primero hay que registrarse, pasar el
    screening y completar **40 horas pagadas** para desbloquear el link. No es
    inmediato, pero el sitio tiene roles sencillos de Outlier que atraen mucha gente.
18. **RemoExperts — monto no publicado, fiabilidad dudosa.** Botón "Refer & Earn" por
    vacante. Sacar el link es fácil, pero hay reportes de bonos no pagados — no contar
    con este ingreso hasta verificar un pago real.

### Sin programa (no perder tiempo por ahora)

- **Lilt, Surge AI, Aligned Labs, RWS TrainAI:** no hay programa para contribuidores.
- **Rise Data Labs:** programa anunciado pero **aún no abierto** — revisar su FAQ cada
  cierto tiempo (experts.risedatalabs.com); cuando se abra, el disparador será
  aprobación + 20 h.

---

## Qué hacer cuando tengas los links

1. Anotar cada link junto a su plataforma (este mismo documento sirve de registro).
2. Llenar el campo `referral_url` en `data/platforms.json` (hoy todos están en `null`).
3. Reconstruir el sitio (`python3 scripts/build.py`) y desplegar — el botón "Aplicar"
   usará el link de referido.
4. Añadir en el sitio un aviso de que algunos enlaces son de referido (transparencia;
   no cambia lo que le pagan al visitante).

## Notas de investigación

- Investigación web del 1 de diciembre de 2026. Los montos de fuentes secundarias
  (aiworkexpert, trainearn.ai, aitrainerscout, aigigjobs, hirefeed, referraldrop,
  datapacts) se marcan como tales; los de fuentes oficiales se indican con la URL.
- Los programas cambian con frecuencia y muchos montos solo se ven dentro del panel
  tras iniciar sesión. Si un link o monto no coincide con lo de aquí, manda lo que
  diga la plataforma.
- No se modificó ningún archivo del repo salvo este documento. No se hizo commit ni push.

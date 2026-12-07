# Auditor AC · Proyecto

App de Gonzalo Gabriel Pereira (médico pediatra y terapista intensivo pediátrico) para su trabajo de **auditor médico de medicamentos de alto costo y baja incidencia** en una prepaga (búsqueda interna de Swiss Medical, diciembre 2026). Séptima app con avance diario.

- **Versión:** 0.11 (07/12/2026) · nombre visible: «Auditor Médico»
- **Repo:** gpereira-ucip/auditor-ac (público) · rama main · se publica en https://gpereira-ucip.github.io/auditor-ac/
- **Dentro de Claude:** el mismo index.html publicado como página de Claude, con las capacidades `sample` (Claude lee el caso, también fotos) y `tts` (voz de Claude).

## Qué hace hoy
1. **Caso:** pegar texto, soltar .txt/.pdf (pdf.js desde cdnjs si hay red) o foto (solo dentro de Claude). «Leer y armar el caso» → ficha editable (paciente, afiliado, plan, edad, peso, Dx, CIE-10, pedido, dosis, cantidad, duración, prescriptor, matrícula, institución), etiquetas (leche, oncológico, biológico, EPF, hormonal, anticuerpo VSR, VIH, discapacidad, judicial), checklist de documentación, alertas y preguntas al prescriptor (con Claude). Fuera de Claude: lectura local por expresiones regulares + botón «Copiar pedido para Claude». Casos recientes (localStorage `aac.cases`, máx. 60). Si se pega otro caso sobre uno abierto (cambia afiliado, DNI, paciente, medicamento o el texto entero), «Leer y armar el caso» arma un caso nuevo y el anterior queda guardado con su dictamen; «Era el mismo caso» lo deshace. `save()` tampoco pisa el texto del caso abierto con otro caso pegado.
2. **Dictamen:** 4 sentidos (Autorizo / con condiciones / Solicito información / No autorizo), cantidad, vigencia, condiciones, chips de normativa, evidencia; texto armado automático (editable; si se edita a mano no se pisa hasta «Rearmar»). Con Claude: «Pedirle a Claude que lo redacte».
3. **Correo:** Para (Autorizaciones), CC (coordinación; farmacia si se autoriza; legales si es judicial), CCO a la casilla de trabajo propia solo si el caso puede escalar (No autorizo, Solicito información o judicial); cada campo explica por qué. Avisos si la CCO es correo personal (Ley 25.326). Copiar todo, copiar texto, mailto, .eml (Outlook lo abre como borrador).
4. **Escuchar:** caso, dictamen o todo junto; velocidad; barra de pausa/stop. Voz de Claude (`tts`) o la del sistema (`speechSynthesis`, es-AR).
5. **Biblioteca:** Normativa verificada (14 normas con enlace oficial), Nomenclador (Anexo II Res. 201/2002 por OCR, 919 entradas, búsqueda con códigos vecinos), Mi curso (resumen propio de las respuestas de la Diplomatura UTN 2024 y casos resueltos), Evidencia (fuentes), Mis PDF (IndexedDB, solo en el equipo), Ideas y Novedades.
6. **Ajustes:** firma, cargo, correo de trabajo, casillas por rol, anonimizar antes de mandar a Claude (activado por defecto), respaldo (copiar/pegar JSON), borrar casos.

## Reglas de trabajo (mandan)
- Un solo `index.html` que funciona abierto como archivo, en GitHub Pages y dentro de Claude. **Se edita `src.html`** y se compila con `python3 build.py` (inyecta `nn.json`, el nomenclador). Parches de Python con reemplazos exactos (assert count==1).
- Pocos botones, grandes (≥44 px), barra inferior de 4 pestañas. Estética: tipografía Barlow (texto) + Barlow Semi Condensed (títulos y marca), blanco/tinta #101418, grises cálidos, rojo #c4122f como único color de acento (nada de amarillo y negro), claro y oscuro. Nombre visible: «Auditor Médico». Logo: cruz blanca en negativo sobre cuadrado rojo (encabezado, favicon, icon-192/512). Gonzalo puede cargar otro logo desde Ajustes (queda en su navegador).
- Sin alert/confirm/prompt. No borrar las `<meta name="description">`, `og:*` ni `<link rel="manifest">`.
- **Datos de pacientes:** nunca al repo (es PÚBLICO). Ejemplos inventados. Los casos se guardan solo en el navegador. Anonimizar antes de mandar a Claude.
- **Normativa y contenido clínico:** nada de memoria. Toda norma nueva se verifica en fuente oficial (Boletín Oficial, argentina.gob.ar, SSSalud, ANMAT) y se anota con fecha en «Fuentes verificadas». Sin dosis cargadas. Lo clínico nuevo va marcado «pendiente de revisión de Gonzalo».
- No subir material con derechos de terceros (módulos de la UTN, libros): solo resúmenes propios; los PDF los carga Gonzalo en «Mis PDF».
- Probar: `python3 tests.py index.html` (Playwright, Chrome en /usr/bin/google-chrome) → «TODO OK». Ampliarlo con lo nuevo. Mirar capturas en 390 px y 1280 px, claro y oscuro.
- Subir la versión: constante `VERSION` y `NEWS` en src.html.
- Nunca perder casos guardados: si cambia la estructura de `aac.cases` o `aac.cfg`, migrar.

## Fuentes verificadas (01/12/2026)
- Ministerio de Salud, comunicado del 30/04/2026 «Salud envía ampollas de nirsevimab a las jurisdicciones…» (https://www.argentina.gob.ar/noticias/salud-envia-ampollas-de-niservimab-las-jurisdicciones-para-proteger-ninos-prematuros-y-con), verificado 07/12/2026: nirsevimab en reemplazo del palivizumab en la Campaña de Invierno 2026, una dosis entre mayo y agosto; población: prematuros ≤32 sem o <1500 g y ≤6 meses al inicio de la temporada; <29 sem y <1000 g y ≤1 año; cardiopatía congénita con hiperflujo pulmonar hasta 1 año; oxígeno domiciliario sin importar EG ni peso. Complementa la vacuna VSR en embarazadas. Es comunicado, no resolución: en «Recomendaciones, manuales y lineamientos» (argentina.gob.ar/salud/inmunoprevenibles) no hay todavía lineamientos técnicos de nirsevimab (solo los de vacuna VSR en embarazadas, 2024, y el memorándum de inicio de vacunación del 12/01/2026). Comunicado del 08/04/2026 (Campaña de Invierno 2026) confirma el reemplazo. Cargado como norma `vsr26`.
- PubMed (05/12/2026), anticuerpo VSR (conector PubMed, PMID/DOI/volumen/páginas comprobados): Garegnani 2021 Cochrane palivizumab (PMID 34783356, DOI 10.1002/14651858.CD013757.pub2), AAP 2014 (PMID 25070315, DOI 10.1542/peds.2014-1665), Hammitt 2022 MELODY (PMID 35235726, DOI 10.1056/NEJMoa2110275), Drysdale 2023 HARMONIE (PMID 38157500, DOI 10.1056/NEJMoa2309189), Simões 2023 análisis combinado y extrapolación a cardiopatía/DBP/<29 sem (PMID 36634694, DOI 10.1016/S2352-4642(22)00321-2). Resúmenes propios en EV_CLAVE.palivizumab, sin dosis.
- Res. MS 4218/2023 (vacuna VSR en gestantes de 32 a 36 semanas, Calendario Nacional, BO 18/12/2023, vigente 01/01/2024; menciona la estrategia combinada con monoclonal en prematuros respaldada por la CoNaIn) – argentina.gob.ar/normativa, verificada 05/12/2026.
- PubMed (03/12/2026), hormona de crecimiento (conector PubMed, PMID/DOI/volumen/páginas comprobados): Grimberg 2016 PES (PMID 27884013, DOI 10.1159/000452150), Collett-Solberg 2019 GRS (PMID 31514194, DOI 10.1159/000502231), Hokken-Koelega 2023 PEG/SGA (PMID 36635911, DOI 10.1210/endrev/bnad002), Schilbach 2026 GRS acción prolongada (PMID 42676236, DOI 10.1093/ejendo/lvag167), Linglart 2026 talla baja idiopática (PMID 42658741, DOI 10.1159/hrp/adaag008, publicación anticipada). Resúmenes propios en EV_CLAVE.hormona, sin dosis.
- PubMed (02/12/2026), APLV: ESPGHAN 2024 (PMID 38374567), WAO DRACMA XII 2024 (PMID 38706757), DRACMA VII 2023 (PMID 37546235), DRACMA XI 2024 (PMID 39310372), Robert 2024 (PMID 38952569). Resúmenes propios en EV_CLAVE de src.html.
- Ley 27.305 (leche medicamentosa) – boletinoficial.gob.ar 09/11/2016.
- Ley 26.682 art. 7 (prepagas: PMO + discapacidad, sin carencias PMO) – argentina.gob.ar.
- Res. MS 201/2002 (PMO) y Plan Materno Infantil (100% medicamentos del niño hasta 3 años) – argentina.gob.ar.
- Ley 27.611 art. 20 (Mil Días: leche y fórmulas con prescripción al 100%; la brinda la obra social o prepaga) – Res. MS 409/2022.
- Res. SSSalud 3934/2024 (planes cerrados: prescriptor de cartilla; control de DDJJ de conflicto de interés) – BO 28/10/2024.
- Res. MS 4912/2024 (Guía de Buenas Prácticas de Mandas Judiciales) – BO 21/10/2024.
- SUR (Res. 1200/2012) → SURGE (Res. 731/2023); SIGMAC (Res. 1800/2025).
- Ley 26.689 (EPF) y Dto. 794/2015; Ley 27.553 (recetas electrónicas) y Dto. 98/2023; Ley 25.326 arts. 7, 8 y 10.
- CONETEC (argentina.gob.ar/salud/conetec).
- Nomenclador: Anexo II Res. 201/2002 (copia del Drive de Gonzalo, OCR). Revisar contra el original.

## Pendientes / problemas abiertos
- Que Gonzalo pruebe v0.9 con casos reales del día: si alguna renovación del mismo paciente se separa sin querer (o dos casos no se separan), anotar el ejemplo (inventado) para ajustar `isOtherCase`.
- Revisión de Gonzalo de la bibliografía y los pasos de hormona de crecimiento (v0.8) y de anticuerpo VSR (v0.10).
- VSR: cuando el Ministerio publique lineamientos técnicos o una resolución de nirsevimab, reemplazar el comunicado del 30/04/2026 (norma `vsr26`) por ese documento. Revisión de Gonzalo de los grupos de riesgo y del paso «si piden palivizumab, pedir el motivo» (v0.11).
- Revisión de Gonzalo de las 8 plantillas de dictamen (v0.6): textos de análisis y puntos de control (generales, sin dosis ni valores).
- Si un push a GitHub falla con 403, NO se pierde el trabajo: se publica en la página de Claude y se anota acá; la próxima sesión con acceso lo recupera y lo sube.
- Sumar bibliografía clave verificada (EV_CLAVE + EV_Q) para biológicos, oncológicos y EPF (VSR hecho en v0.10), una por corrida, con PMID y DOI comprobados en PubMed.
- El OCR del nomenclador a veces corre el código una línea (se muestran códigos vecinos). Mejorar la tabla a mano por capítulos.
- Cargar las casillas reales de Swiss Medical cuando Gonzalo las tenga (se cargan en Ajustes, no en el repo).
- Verificar el enlace del Vademécum (hoy apunta al de PAMI); buscar el buscador oficial de ANMAT vigente.

## Registro
- 01/12/2026 · v0.1 · Primera versión (creada en conversación con Gonzalo).
- 01/12/2026 · v0.2 · Mi curso: resúmenes propios de los 11 módulos y de «Búsqueda de evidencia» (sin reproducir textos de la UTN) y método para dictaminar. v0.2.1: correcciones de lectura detectadas con un caso de prueba inventado (APLV, 14 meses).
- 01/12/2026 · v0.3 · Revisión de diseño (crítica de usabilidad): ficha con solo lo leído y lo faltante plegado, normativa marcada visible y el resto en «Sumar otra norma», campos del dictamen según el sentido, tilde verde por paso terminado, «modo local» en vez de «sin conexión», chips de 44 px.
- 01/12/2026 · v0.4 · Paleta roja (#c4122f) en lugar de amarillo/negro, por pedido de Gonzalo. Pendiente: Gonzalo va a mandar su propio logo para el encabezado y el ícono.
- 01/12/2026 · v0.5 · Nombre visible «SOS Auditor Médico». Logo de Gonzalo: se carga desde Ajustes → Mi logo y se guarda en localStorage (aac.logo); la imagen NO se sube al repo público.
- 01/12/2026 · v0.5.1 · Título de la pantalla principal: «Caso» (pedido de Gonzalo: textos sobrios, nada obvio).
- 02/12/2026 · v0.6 · (tarea diaria) Mejora 1: plantillas de dictamen por tipo de pedido (8 tipos), elegida sola según el caso, con su norma y puntos de control verificado/pendiente; placeholders de cantidad/vigencia/condiciones por tipo. Pendiente de revisión de Gonzalo. El push de esa corrida fue rechazado (403) y se recuperó desde la página de Claude.
- 02/12/2026 · v0.7 · Nombre «Auditor Médico» y logo de cruz blanca sobre rojo; tipografía Barlow; velocidad de lectura 1×/1,25×/1,5×/2× (la voz de Claude llega a 1,5×: a 2× usa la del sistema); «Sugerir resolución»: bibliografía propia por tipo de pedido (EV_CLAVE) + búsqueda en PubMed (dentro de Claude con el conector PubMed por la capacidad mcp; fuera, con E-utilities de NCBI) + síntesis citada con Claude (sample); cada fuente con link a PubMed y DOI; «Usar en el dictamen». Caso de práctica inventado de APLV a los 2 meses.

- 2026-12-02 v0.7.1: encabezado «SOS AUDITOR» chico arriba y «MÉDICO» grande abajo, ambos en mayúsculas (pedido de Gonzalo). Título y manifest: «SOS Auditor Médico».
- 2026-12-02 v0.7.2: logo de Gonzalo redibujado en SVG (cuatro cuadrados rojos #c40233 que forman la cruz en negativo; «SOS AUDITOR» arriba, «MEDICO» grande abajo, gris oscuro #3d3537). Esa cruz es también el ícono de la app (icon-192/512, favicon). Se ocultó la etiqueta «modo local». No cambiar sin pedido.
- 2026-12-02 v0.7.3: el encabezado usa la imagen del logo que pasó Gonzalo (#brandImg, PNG embebido), con su tipografía original. No redibujar ni cambiar la fuente.
- 2026-12-03 v0.8: (tarea diaria) pedido pendiente de Gonzalo: bibliografía clave de hormona de crecimiento en «Sugerir resolución» (5 guías/consensos verificados en PubMed con PMID y DOI) y pasos citados sin dosis (SUG_LOCAL.hormona), pendientes de revisión. Solo se usa con somatropina (no con análogos de GnRH, que comparten la etiqueta «hormona»). Pruebas nuevas con casos inventados.
- 2026-12-03 · v0.8 subida a GitHub desde la página de Claude (sesión con Gonzalo). La tarea diaria se rehízo con el repo auditor-ac autorizado, para que no vuelva el 403.
- 2026-12-04 v0.9: (tarea diaria) arreglo prioritario: pegar otro caso sobre uno abierto ya no lo pisa. `isOtherCase` compara la lectura local del texto anterior y del nuevo (afiliado, DNI, paciente, medicamento; si no hay datos, cuánto se parecen las palabras): si es otro, arma un caso nuevo y avisa con «Era el mismo caso» para deshacer. Pruebas nuevas con casos inventados.
- 2026-12-05 v0.10: (tarea diaria) pedido pendiente de Gonzalo: bibliografía clave de anticuerpo VSR (palivizumab/nirsevimab) en «Sugerir resolución», 5 referencias verificadas en PubMed con PMID y DOI, pasos citados sin dosis (SUG_LOCAL.palivizumab), Res. MS 4218/2023 en la normativa (se marca sola con la etiqueta VSR) y punto de control «vacuna materna». Pendiente de revisión. Prueba nueva con caso inventado.
- 2026-12-07 v0.11: (tarea diaria) pendiente de la corrida anterior: recomendación oficial vigente de anticuerpo VSR. Comunicado del MS del 30/04/2026 (Campaña de Invierno 2026, nirsevimab en reemplazo del palivizumab) cargado en Normativa como `vsr26` (se marca solo con la etiqueta VSR), en el primer punto de control de la plantilla (mismo índice, texto más preciso; punto nuevo al final para no correr los tildes de casos guardados) y en los pasos de «Sugerir resolución». Pendiente de revisión. Pruebas nuevas.

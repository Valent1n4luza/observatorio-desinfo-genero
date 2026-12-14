---
name: observatorio-desinfo-genero
description: Flujo replicable y auditable para monitorear y analizar narrativas de desinformación de género en redes sociales (TikTok vía Apify, transcripción con Whisper, análisis de narrativas y emocionalidad con subagentes, consolidación, auditoría y reporte en prosa, Excel y HTML). Úsala siempre que la usuaria quiera monitorear, recopilar, scrapear, transcribir o analizar contenido sobre desinformación de género, violencia política de género, ataques a candidatas, narrativas antigénero, "ideología de género", misoginia en línea o campañas coordinadas contra mujeres o personas LGBTIQ+, en cualquier país o contexto político (EE.UU., Brasil, Chile u otro), aunque no diga "observatorio", "skill" ni "Apify". También cuando quiera crear un escenario nuevo de monitoreo, retomar uno existente, auditar un análisis o generar el reporte final de un escenario.
---

# Observatorio de desinformación de género

Este flujo convierte una pregunta de investigación ("¿qué narrativas de desinformación de género circulan en TikTok sobre candidatas en EE.UU.?") en un repositorio de evidencia que **otra persona puede auditar y replicar** con los mismos datos y los mismos pasos. Esa es la idea central: no basta con delegar el análisis a la IA; la usuaria tiene que poder defender cada número del reporte, saber qué se leyó, cómo se clasificó y qué quedó fuera.

Por eso el flujo tiene tres principios que guían todas las decisiones:

1. **Humano en el bucle.** La usuaria aprueba cada fase antes de que empiece. Nada se descarga, se paga, se analiza ni se publica sin su "sí" explícito. Al terminar cada fase, muestra lo que salió y pregunta antes de seguir. Si dudas, pregunta: aquí es preferible preguntar de más que actuar solo.
2. **Los originales no se tocan.** Lo que devuelve Apify se guarda tal cual en `01_crudo/` con su huella SHA-256. Todo lo demás (transcripciones, análisis, reportes) se deriva de ahí y se puede regenerar.
3. **Transparencia total sobre la cobertura.** Los modelos a veces analizan solo una muestra sin avisar. Aquí se cuenta siempre: cuántos registros se descargaron, cuántos se transcribieron, cuántos analizó íntegramente cada subagente, y qué porcentaje del total representa cada conclusión.

Los reportes salen bilingües (español e inglés). Las citas textuales se conservan en su idioma original con traducción al lado.

## Dónde vive todo

- Skill (código y referencias): la carpeta de esta skill, `scripts/` y `references/`.
- Proyectos: `<carpeta-de-usuario>/Documents/Observatorio-Desinformacion-Genero/<escenario>/` (se puede cambiar con la variable de entorno `OBSERVATORIO_DIR`)
- Clave de Apify: `<carpeta-de-usuario>/Documents/Observatorio-Desinformacion-Genero/.env` con la línea `APIFY_TOKEN=...`. La clave nunca va dentro de la skill, de un reporte ni de un mensaje. Si no existe, explica cómo crearla (ver `references/apify.md`) y espera.

Todos los scripts se corren con `python <ruta-skill>/scripts/<script>.py --proyecto <carpeta-del-escenario> ...` y cada uno escribe una línea en `bitacora.jsonl` del proyecto (qué se hizo, cuándo, con qué parámetros, cuántos registros). Esa bitácora es la columna vertebral de la metodología.

## Estructura de un escenario

```
<escenario>/
├── 00_escenario/       escenario.md (contexto), parametros.json, reglas.md (hard rules)
├── 01_crudo/           respuestas originales de Apify + manifiesto con SHA-256. Solo lectura.
├── 02_media/           videos y audios descargados
├── 03_transcripciones/ una transcripción JSON por video (modelo Whisper, idioma, segmentos)
├── 04_registros/       un registro normalizado por publicación (metadatos + texto + transcripción)
├── 05_lotes/           lote_1 … lote_N: cada subagente recibe solo su carpeta
├── 06_analisis/        lote_1 … lote_N: donde cada subagente escribe SU análisis
├── 07_resultados/      consolidado: Excel, resumen.json, señales de coordinación
├── 08_auditoria/       muestra para revisión humana, verificación de citas, cobertura
├── 09_reporte/         reporte_es.md, reporte_en.md, reporte.html
└── bitacora.jsonl
```

La usuaria puede agregar carpetas o subtemas propios; respeta lo que ya exista y no reorganices sin preguntar.

## Fases

Antes de empezar, averigua en qué punto está la usuaria: ¿escenario nuevo o uno existente? Si existe, lee `bitacora.jsonl` y retoma desde la última fase completada. Corre `scripts/check_setup.py` la primera vez en cada sesión; dice qué falta instalar o configurar.

### Fase 1: Escenario y parámetros

Objetivo: que el contexto y los límites queden escritos **antes** de recolectar nada.

1. Crea la carpeta: `scripts/init_project.py --nombre <slug> [--pais EEUU]`. Copia plantillas de escenario, parámetros y reglas.
2. Conversa con la usuaria para llenar `00_escenario/escenario.md`: país, periodo, hecho político (elección, debate, ley), actores de interés (candidatas, activistas, periodistas), pregunta de investigación, y lo que ya sabe (cuentas monitoreadas antes, sitios web, palabras clave vistas). Si hay contexto en `references/contextos/<pais>.md`, úsalo como punto de partida, pero los hechos políticos cambian rápido: confirma con ella o con una búsqueda web cualquier dato actual y cita la fuente en el escenario.
3. Llena `parametros.json` con ella (ver `references/parametros.md`): consultas de búsqueda, hashtags, perfiles, fechas, idioma, tope de resultados y presupuesto máximo en dólares, y expresión booleana de filtro (`AND`/`OR`/`NOT`) sobre texto y transcripción.
4. Llena `reglas.md`: los hard rules. Por defecto: tope de gasto, no descargar perfiles privados, no identificar a personas privadas en reportes, solo contenido público, el borrado de datos crudos lo decide la usuaria.

**Checkpoint:** muestra el escenario y los parámetros resumidos y pide aprobación.

### Fase 2: Plan de recolección y costo

`scripts/plan_tiktok.py --proyecto <p>` arma el input exacto para el actor `clockworks/tiktok-scraper` y estima el costo máximo. TikTok no entiende búsquedas booleanas: cada término `OR` se vuelve una búsqueda aparte, y los `AND`/`NOT` se aplican después, localmente (fase 4). Explícale esto en simple.

**Checkpoint:** muestra el plan (búsquedas, cantidad máxima de resultados, costo estimado frente al tope de `reglas.md`) y pide autorización explícita para gastar. Si el costo supera el tope, no sigas: propón reducir.

### Fase 3: Recolección

`scripts/run_apify.py --proyecto <p> --plan <archivo-plan> --confirmo` ejecuta el actor, espera, y guarda el dataset tal cual en `01_crudo/` con su SHA-256 en `01_crudo/manifiesto.json`. Sin `--confirmo` no ejecuta; solo agrégalo después del "sí" de la usuaria.

Si la recolección falla o devuelve errores (`PROFILE_PRIVATE`, `NOT_FOUND`), repórtalo con números; no reintentes en silencio porque cada intento cuesta.

**Checkpoint:** cuántos registros llegaron, de cuántas búsquedas, rango de fechas, cuántos con error, costo real según Apify. Pregunta si descargar los videos.

**Sin Apify (datos propios):** si la usuaria no tiene crédito, o los datos vienen de otra vía (recolección manual, otras herramientas de investigación, datos compartidos por otra organización), usa `scripts/import_data.py --proyecto <p> --publicaciones datos.csv [--comentarios comentarios.csv] --fuente "cómo se recolectaron"` en lugar de las fases 2 y 3. Las plantillas de columnas están en `assets/plantillas/importar_publicaciones.csv` e `importar_comentarios.csv`; solo `id`, `url` y `texto` son obligatorias. Los archivos originales quedan en `01_crudo/importado/` con su SHA-256. Si una fila trae `archivo_video`, se copia a `02_media/` para transcribirlo. Desde ahí el flujo sigue igual en la fase 4, paso 3 (`prepare_records.py`), y funciona para cualquier plataforma.

### Fase 4: Descarga, transcripción y registros

1. `scripts/download_media.py --proyecto <p>` baja los videos con yt-dlp (gratis, en el PC) y extrae audio. Los que fallen quedan listados; no se esconden.
2. `scripts/transcribe.py --proyecto <p> [--limite 3] [--idioma en]` transcribe con Whisper local: large-v3 si hay GPU, small si no. Antes de transcribir todo, transcribe 3 (`--limite 3`) y muéstraselos a la usuaria para confirmar calidad e idioma, porque un error aquí arrastra todo el análisis. Si el idioma detectado no está en `idiomas_esperados`, el script retranscribe forzando el esperado y marca `idioma_dudoso`. Para un escenario de un solo idioma, pon solo ese idioma en `idiomas_esperados`.
3. `scripts/prepare_records.py --proyecto <p>` une metadatos, texto y transcripción en `04_registros/<id>.json`, aplica el filtro booleano y marca cada registro como `incluido` o `excluido` con el motivo. Nada se borra; los excluidos también se cuentan.

**Checkpoint:** totales: descargados, transcritos, incluidos por el filtro, excluidos (con motivos). Pregunta si pasar al análisis y con cuántos subagentes.

### Fase 5: Análisis con subagentes

Aquí está el mayor riesgo de alucinación: un solo modelo con todos los registros en contexto tiende a inventar, mezclar o resumir sin leer. Por eso:

1. `scripts/make_batches.py --proyecto <p> --lotes N` reparte los registros incluidos en **N ≤ 5 lotes**. Cada lote es una carpeta con copias de sus registros y un `asignacion.json` con la lista exacta de IDs.
2. Lanza **un subagente por lote, todos en el mismo turno**, con el modelo `sonnet`. A cada uno dale **solo** la ruta de su lote, la ruta de salida `06_analisis/lote_k/`, el escenario y el libro de códigos. El prompt completo está en `references/prompt_subagente.md`; léelo y úsalo tal cual, reemplazando las variables. No le pases registros de otros lotes ni tu propio resumen: cada uno trabaja con su ventana limpia y escribe su propio archivo.
3. Cada subagente escribe un JSON por registro (narrativas, emociones, actor atacado, recursos, citas textuales como evidencia, confianza) y un `resumen_lote.md`. El esquema y las categorías están en `references/libro_codigos.md`.
4. Tú (Claude principal) **no reanalizas** el contenido ni completas registros que un subagente no haya escrito. Si faltan, se reportan como faltantes o se relanza ese lote.

Si hay más registros de los que caben razonablemente (más de ~60 por lote), propón a la usuaria una muestra aleatoria con semilla fija (`make_batches.py --muestra M --semilla 42`) y deja escrito en el reporte que es una muestra, de qué tamaño y cómo se sacó.

**Checkpoint:** cuántos registros analizó cada lote frente a los asignados.

### Fase 6: Consolidación y auditoría

1. `scripts/coordination.py --proyecto <p>` busca señales de comportamiento coordinado: textos casi idénticos entre cuentas distintas, mismas combinaciones de hashtags, mismo audio original en varias cuentas, publicaciones concentradas en ventanas cortas y cuentas que se repiten. Son **señales a investigar, no pruebas**: escríbelo así siempre. Los umbrales quedan en la bitácora.
2. `scripts/consolidate.py --proyecto <p>` valida cada análisis contra el esquema, **verifica que cada cita textual exista de verdad** en el texto, la transcripción o los comentarios del registro, calcula cobertura (asignados frente a analizados, y lecturas completas), agrega narrativas, emociones, blancos y recursos con porcentajes y su base, y genera `07_resultados/observatorio.xlsx` (incluye la hoja de coordinación) y `resumen.json`.
3. `scripts/audit_sample.py --proyecto <p> --n 20` saca una muestra aleatoria (semilla registrada) para que la usuaria revise a mano y compare con la clasificación del subagente. Al revisarla, ella puede anotar acuerdo o desacuerdo en el Excel; vuelve a correr el script con `--leer` para calcular el porcentaje de acuerdo.

**Checkpoint:** muestra cobertura, citas no verificadas (si hay, son posibles alucinaciones: muéstralas), señales de coordinación y la muestra de auditoría. Recomienda que la usuaria revise la muestra antes del reporte. No sigas al reporte hasta que lo decida.

### Módulo forense de respuestas (opcional, se combina con las fases anteriores)

Responde a otra pregunta: **¿cómo le responde el público a las candidatas, comparado con los candidatos?** Las fases 2 a 6 analizan contenido *sobre* las candidatas; este módulo analiza los comentarios *en* sus propias publicaciones. Sin un grupo de comparación de hombres no se puede atribuir una diferencia al género, así que pídelo siempre.

1. **Actores:** `00_escenario/actores.csv` con las columnas `tiktok,nombre,genero(F/M),partido,cargo,distrito,rol,fuente,incluir`. Pon candidatas y candidatos comparables (mismo distrito o carrera) y equilibra por partido, para no sesgar ideológicamente la muestra. Cada fila lleva su fuente (CAWP, Ballotpedia, sitio oficial) y la cuenta de TikTok verificada: no adivines cuentas, porque una cuenta falsa contamina todo.
2. **Plan:** en `parametros.json` deja `perfiles` vacío (se leen de `actores.csv`), pon `resultados_por_busqueda` = videos por perfil y `comentarios_por_video` alto (100 a 300). TikTok entrega primero los comentarios "relevantes", no los cronológicos, así que pedir pocos comentarios sesga las métricas de rapidez. Corre `plan_tiktok.py` y pide autorización como siempre.
3. **Recolección:** `run_apify.py`. Los comentarios de todos los videos llegan juntos; el script los separa por video en `01_crudo/comentarios/`.
4. `scripts/forense.py --proyecto <p> metricas` calcula:
   - la latencia de cada comentario (segundos desde la publicación);
   - el porcentaje de comentarios en ≤120 s y ≤5 min;
   - la ráfaga máxima de autores distintos en la ventana temprana;
   - la densidad de comentarios por video y la cobertura (recolectados frente a reportados);
   - los comentarios copiados entre cuentas;
   - los comentaristas que aparecen en 3 o más actores;
   - las palabras frecuentes según el género del actor.

   Son indicadores de manipulación coordinada en la línea del marco FIMI: **señales, no pruebas**.
5. `forense.py ... lotes --lotes N` (N ≤ 5) prepara lotes de comentarios. Lanza un subagente Sonnet por lote, en el mismo turno, con el mensaje: "Lee y cumple exactamente `<lote>/INSTRUCCIONES.md`". A los subagentes **no** se les dice el género de la persona destinataria, para no sesgarlos hacia la hipótesis. Si hay muchos comentarios, ofrece una muestra con semilla (`--muestra M`).
6. `forense.py ... consolidar` cruza la clasificación con las métricas: negatividad, odio y ataque de género por actor y por género, negatividad en la ventana temprana y narrativas en comentarios. Genera `07_resultados/forense.json` y `forense.xlsx`.
7. Para la auditoría humana, la usuaria revisa una muestra de la hoja "Comentarios" del Excel.

En el reporte, las comparaciones entre mujeres y hombres van siempre con su n, y las limitaciones se escriben explícitamente: cobertura de comentarios, orden por relevancia, tamaño del grupo de comparación y diferencias de popularidad entre actores.

### Fase 7: Reporte

Lee `references/reporte.md` antes de escribir. En resumen:

- `09_reporte/reporte_es.md` y `reporte_en.md`: hallazgos en prosa, narrativas con ejemplos citados (con enlace y fecha), emocionalidad con porcentajes **siempre con su n**, señales de coordinación con cautela, y una sección de **metodología y limitaciones** generada a partir de `bitacora.jsonl` (fechas, parámetros, actor y versión, modelo Whisper, cantidad de subagentes y modelo, cobertura, acuerdo de la auditoría humana).
- `09_reporte/reporte.html`: `scripts/build_html.py --proyecto <p>` arma un panel visual con paneles de colores a partir de `resumen.json` y los textos del reporte. Después de generarlo, mejora el diseño si la usuaria lo pide (puedes usar las skills de diseño disponibles), pero sin cambiar ningún número.
- El Excel de `07_resultados/` es parte del entregable: una hoja por registro, una por narrativa, una de emociones, una de coordinación, una de cobertura y una de metodología.

Nada se publica ni se comparte fuera del PC sin que la usuaria lo pida.

## Cuidados éticos y de calidad

- Clasificar algo como "desinformación" es una hipótesis analítica, no un veredicto. El libro de códigos distingue entre contenido falso verificable, engañoso o descontextualizado, ataque misógino sin afirmación verificable, y sátira. Si un subagente no puede saber si algo es falso, debe decirlo.
- Las personas públicas (candidatas, autoridades, medios) se pueden nombrar. Las cuentas de personas privadas se reportan agregadas o seudonimizadas, salvo que la usuaria decida otra cosa con un motivo.
- El contenido puede ser violento o sexualmente explícito. Los subagentes lo describen con precisión pero sin reproducirlo más de lo necesario como evidencia.
- No inventes números. Si un dato no está en `resumen.json` o en la bitácora, no va al reporte.

## Agregar plataformas o escenarios

El flujo está hecho para replicarse: un escenario nuevo es otra carpeta con otro `escenario.md` y otros `parametros.json`; todo lo demás se reutiliza. Para otra plataforma (X, Reddit, Threads) se agrega un script de recolección que deje los datos en `01_crudo/` y una función de normalización en `prepare_records.py` con el mismo esquema de registro. `references/apify.md` tiene los actores de X y Reddit ya investigados. Si la usuaria lo pide, impleméntalo siguiendo ese patrón.

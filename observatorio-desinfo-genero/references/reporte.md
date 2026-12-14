# Cómo escribir el reporte final

El reporte tiene que poder defenderse frente a una persona escéptica: cada afirmación se apoya en un número de `resumen.json` (con su n), en una cita verificada o en la bitácora. Si algo no está ahí, no va.

## Antes de escribir

1. Lee `07_resultados/resumen.json`, `07_resultados/coordinacion.json`, `08_auditoria/verificacion_citas.json`, `08_auditoria/acuerdo_humano.json` (si existe), los `06_analisis/lote_*/resumen_lote.md` y `bitacora.jsonl`.
2. Para ejemplos y citas, usa **solo citas con estado `verificada` o `aproximada`**. Nunca uses una `no_encontrada`.
3. Si la cobertura es menor a 100% o hubo muestreo, eso va en el primer párrafo, no escondido al final.

## Estructura de `reporte_es.md`

`reporte_en.md` sigue la misma estructura, traducida. Las citas quedan en su idioma original; en la versión en español se agrega la traducción al español y en la versión en inglés, al inglés.

```markdown
# <Título del escenario>
**Periodo:** … · **Plataforma:** TikTok · **Publicaciones analizadas:** N de M recolectadas (X %)

## Resumen ejecutivo
3 a 5 puntos con los hallazgos principales, cada uno con su número y su base.

## Contexto
Del escenario: qué estaba pasando, por qué se monitoreó y la pregunta de investigación.

## Narrativas identificadas
Por cada narrativa relevante, en orden de frecuencia:
### N0X · Nombre (n publicaciones, Y % de las relevantes)
Qué dice, cómo se construye, a quién apunta y qué recursos usa.
> "cita textual" (traducción) · [@cuenta o "cuenta privada", fecha](url)

## Emocionalidad
Distribución de la emoción principal con su n, la relación entre narrativas y emociones, y la respuesta en comentarios si se recolectaron.

## Blancos
Tipos de blanco y personas públicas más atacadas. A las personas privadas no se las nombra.

## Señales de coordinación
Lo que se observó, con cautela: "se observaron N publicaciones de K cuentas con texto casi idéntico…". Siempre aclarar que son indicios, que pueden tener explicación orgánica y qué haría falta para confirmarlos.

## Metodología
Generada a partir de la bitácora, para que alguien más pueda repetir el estudio:
- Recolección: actor y build, fechas de ejecución, búsquedas, hashtags y perfiles exactos, resultados por búsqueda, costo.
- Filtro: la expresión booleana y cuántos registros incluyó y excluyó.
- Transcripción: modelo Whisper, dispositivo, cuántos videos se transcribieron y cuántos fallaron.
- Análisis: número de subagentes, modelo, registros por lote, libro de códigos (versión o archivo), y muestreo si lo hubo (tamaño y semilla).
- Control de calidad: porcentaje de citas verificadas automáticamente y porcentaje de acuerdo con la auditoría humana (n).
- Estructura de carpetas, dónde está cada cosa.

## Limitaciones
Sesgo del buscador de TikTok (lo que muestra depende del algoritmo y del país del proxy), contenido borrado, videos sin voz o sin transcripción, límites de la clasificación automática y diferencia entre desinformación verificada y ataque. Añade cualquier limitación específica que haya aparecido.
```

## Tono

Preciso, sobrio, sin adjetivos alarmistas. Distingue entre "el contenido afirma" y "es falso". Usa "publicaciones" y no "usuarios" cuando se cuentan publicaciones.

## Panel HTML

Después de escribir los dos `.md`, corre `scripts/build_html.py`. El panel toma los números de `resumen.json` y la prosa de los `.md`. Si la usuaria quiere más diseño, como ilustraciones, otra paleta o secciones extra, edita `09_reporte/reporte.html` (no la plantilla de la skill, salvo que pida cambiarla para siempre). Puedes usar las skills de diseño disponibles. Nunca cambies los números a mano.

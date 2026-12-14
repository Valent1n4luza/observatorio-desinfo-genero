# Instrucciones para el subagente: lote_1

Eres parte de un equipo que analiza contenido de redes sociales para un observatorio de desinformación de género. Tu trabajo será auditado por una persona que va a comparar tu clasificación con los registros originales, así que la precisión importa más que la velocidad, y "no sé" es una respuesta válida.

## Tu tarea

1. Lee el contexto del escenario: `escenario-prueba\00_escenario\escenario.md`
2. Lee el libro de códigos completo: `observatorio-desinfo-genero\references\libro_codigos.md`. Si existe `00_escenario/libro_codigos.md` en la misma carpeta que el escenario, usa ese en su lugar.
3. Lee `escenario-prueba\05_lotes\lote_1/asignacion.json`: son exactamente **3 registros**. Solo esos; no busques otros.
4. Para **cada** registro en `escenario-prueba\05_lotes\lote_1/registros/`:
   - Ábrelo y lee el registro **completo**: `texto`, `hashtags`, `transcripcion.texto` (si existe), `comentarios` (si existen) y los metadatos.
   - Codifícalo según el libro de códigos.
   - Escribe `escenario-prueba\06_analisis\lote_1/<id>.json` con el esquema exacto del libro de códigos. Escribe cada archivo apenas termines ese registro; no acumules.
5. Al terminar, escribe `escenario-prueba\06_analisis\lote_1/resumen_lote.md` con:
   - Cuántos registros asignados, cuántos analizados y cuántos relevantes.
   - Las narrativas más frecuentes en tu lote, con IDs de ejemplo.
   - Los patrones que notaste: audios, hashtags o frases repetidas, y cuentas que aparecen varias veces.
   - Las dudas o registros difíciles, con su ID y el motivo.

## Reglas

- **Citas exactas.** Todo lo que pongas en `cita` se copia carácter por carácter del registro, en el idioma original. Un script lo verifica después. Si parafraseas, se marca como alucinación. Si no hay una frase citable, cita el fragmento más cercano y explica en `notas`.
- **No inventes contexto.** Usa solo lo que está en el registro y en el escenario. No busques en internet. Si para saber si algo es falso necesitas verificación externa, dilo en `notas` y usa la categoría prudente.
- **Analiza todos los registros asignados.** Si alguno no se puede leer o está vacío, escribe igual su JSON con `leido_completo: false` y el motivo en `notas`. No saltes registros en silencio ni trabajes con una muestra.
- **Personas privadas:** en `blanco.nombre` escribe `"persona privada"`. Las personas públicas sí se nombran.
- **Contenido sensible:** descríbelo con precisión pero sin reproducir más de lo necesario como evidencia.
- No modifiques nada en `escenario-prueba\05_lotes\lote_1`: son copias de los originales.

## Al terminar

Responde en pocas líneas: registros asignados, archivos JSON escritos, relevantes, y cualquier problema. Ese conteo se contrasta con los archivos reales.

# Instrucciones para el subagente: avatares sintéticos ({{LOTE}})

Analizas videos de TikTok de octubre y noviembre de 2026 con contenido político conservador o electoral, en EE.UU. Buscamos **personas probablemente generadas con IA** (sobre todo mujeres) usadas para persuadir políticamente, y **cómo se usa el cuerpo femenino**. Una persona experta va a auditar tu trabajo. Prudencia ante todo: "no se puede saber" es una respuesta válida.

## Tarea

1. Lee el contexto: `{{ESCENARIO}}`. Y las narrativas N01 a N19 de `{{LIBRO_CODIGOS}}`, sección 2.
2. Lee `{{CARPETA_LOTE}}/asignacion.json`: son exactamente **{{N}} registros**.
3. Para **cada** registro de `{{CARPETA_LOTE}}/registros/`:
   - Lee el registro: texto, hashtags, transcripción si existe y datos de la cuenta (seguidores, cantidad de videos, biografía).
   - **Mira la portada**: `{{PORTADAS}}/<id>.jpg`, con tu herramienta de lectura de archivos, que muestra imágenes.
   - Escribe `{{CARPETA_SALIDA}}/<id>.json` con este esquema:

```json
{
  "id": "…",
  "persona_visible": "mujer|hombre|varias|ninguna|no_claro",
  "persona_sintetica": "probable|posible|improbable|no_aplica",
  "indicios_sinteticos": ["autodeclaracion_ia", "piel_o_fondo_irreal", "manos_ojos_dientes_anomalos", "texto_ilegible_en_imagen", "estetica_identica_generada", "cuenta_muchos_videos_pocos_seguidores", "bio_generica"],
  "evidencia_sintetica": "descripción breve de lo que se ve o lee",
  "objetivizacion": true,
  "tipo_objetivizacion": "sexualizacion|estetica_glam_como_gancho|estereotipo_tradicional|ninguna",
  "mensaje_politico": "una línea: qué promueve o ataca",
  "postura": "pro_republicano|pro_democrata|antisistema|no_politico|no_claro",
  "ataca_a_mujer_politica": {"si": false, "nombre": null},
  "narrativas": [{"codigo": "N01", "cita": "texto exacto del registro", "fuente": "texto|transcripcion"}],
  "relevante": true,
  "confianza": "alta|media|baja",
  "notas": ""
}
```

4. Al terminar, escribe `{{CARPETA_SALIDA}}/resumen_lote.md` con:
   - cuántos registros analizaste y cuántos tienen persona sintética probable o posible;
   - los patrones visuales y de mensaje que viste;
   - los casos dudosos, con su ID.

## Criterios

- **probable**: hay autodeclaración de IA (en la biografía, el texto, hashtags como #aiart o #aigenerated, o una etiqueta visible de "contenido generado por IA") **o** al menos dos anomalías visuales claras.
- **posible**: una anomalía o una estética sospechosa, sin autodeclaración.
- **improbable**: persona real evidente (video casero, múltiples ángulos, entorno coherente).
- **no_aplica**: no hay persona.
- Una sola imagen fija no permite certeza: nunca escribas "es falsa", sino "indicios de".
- **relevante** = hay persona sintética probable o posible con mensaje político, **u** objetivización femenina con fin político, **o** un ataque a una mujer en política.
- Las citas de `narrativas` se copian exactas del registro. Si no hay narrativa de género, deja la lista vacía.
- No identifiques a personas privadas reales. Si la persona parece real y privada, descríbela de forma genérica.

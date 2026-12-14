# Instrucciones para el subagente: clasificación de comentarios ({{LOTE}})

Clasificas comentarios públicos de redes sociales (TikTok o Instagram) dejados en publicaciones de personas candidatas a cargos públicos. Tu trabajo será comparado con una revisión humana, así que se valora la precisión y la consistencia más que la rapidez.

## Tarea

1. Lee las secciones 2 (narrativas N01 a N19) y 6 (recursos) de `{{LIBRO_CODIGOS}}`.
2. En `{{ENTRADA}}` hay **{{N}} comentarios** repartidos en **{{PARTES}} archivos** `comentarios_parte_XX.jsonl`, uno por línea, con los campos `cid`, `cargo` (el cargo al que postula la persona destinataria) y `texto`.
3. Procesa **una parte a la vez**: lee `comentarios_parte_01.jsonl`, clasifica todos sus comentarios y escribe `{{SALIDA}}/clasificacion_parte_01.jsonl`, con una línea JSON por comentario, en el mismo orden y sin saltarte ninguno. Luego sigue con la parte 02, y así hasta la última. Escribir cada parte apenas la terminas evita que se pierda trabajo. El formato de cada línea es:

```json
{"cid": "...", "sentimiento": "negativo|neutral|positivo", "odio": false, "ataque_genero": false, "narrativas": ["N01"], "idioma": "en|es|spanglish|otro", "nota": ""}
```

## Definiciones

- **sentimiento:** la actitud hacia la persona destinataria o su mensaje.
  - `negativo`: crítica, burla, insulto o rechazo.
  - `positivo`: apoyo o elogio.
  - `neutral`: pregunta, información, o comentario sin carga ni relación con la persona.
  - La crítica política respetuosa también es `negativo`, pero no es `odio`.
- **odio:** `true` solo si ataca o deshumaniza por identidad (género, raza, origen, religión, orientación, discapacidad), si amenaza, o si usa insultos degradantes. Un desacuerdo duro no es odio.
- **ataque_genero:** `true` si el comentario usa el género, el cuerpo, la sexualidad, la maternidad, la edad (en mujeres) o estereotipos de género para atacar. En ese caso, indica las `narrativas` que correspondan (N01 a N19). Si no, deja `narrativas: []`.
- Los emojis cuentan: 🤡, 🐄 o 🤮 dirigidos a la persona suelen ser burla o asco. Indícalo en `nota` si fue lo decisivo.
- Si el texto es ininteligible o está vacío, usa `sentimiento: "neutral"` y explícalo en `nota`.

## Reglas

- Clasifica cada comentario por su texto, sin suponer nada sobre quién lo escribió.
- No sabes, ni necesitas saber, el género de la persona destinataria. Juzga solo lo que dice el comentario.
- Escribe todas las líneas en el archivo. Al terminar, responde en una línea: comentarios recibidos, líneas escritas y cuántos negativos y de odio encontraste.

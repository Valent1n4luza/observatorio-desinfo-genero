# Libro de códigos: desinformación de género (v1.1, 17-11-2026)

Este libro de códigos es el que leen los subagentes. Para que el análisis se pueda replicar, todos tienen que usar las mismas categorías con las mismas definiciones. Si la usuaria agrega o cambia categorías para un escenario, se copia este archivo a `00_escenario/libro_codigos.md`, se edita ahí y se registra el cambio en la bitácora. Si existe esa copia, se usa en lugar de este archivo.

Se basa en marcos públicos sobre violencia de género facilitada por tecnologías y desorden informativo, adaptados para codificar videos cortos y comentarios:
- Wardle, C. y Derakhshan, H. (2017). *Information disorder*. Consejo de Europa: distingue información errónea, desinformación y malinformación.
- Khan, I. (2023). Informe A/78/288, Relatoría de la ONU sobre libertad de expresión: la desinformación de género se caracteriza por falsedad, intención maliciosa y coordinación.
- ONU Mujeres (2025): definición de violencia de género facilitada por tecnologías.
- Ananías Soto, C., Vergara, K. y Luza, V. (2026). Violencia vicaria digital en Chile: ¿otra violencia facilitada por tecnología? *ACADEMO*, 13(1). https://doi.org/10.30545/academo.2026.n1.1397
- Marco FIMI del Servicio Europeo de Acción Exterior: indicadores de manipulación coordinada (se usan en el módulo forense).

**Historial de versiones:**
- 0.1: versión inicial.
- 1.0: se agregan la malinformación, N14 (edadismo y capacidad cognitiva), N15 (criminalización y corrupción), N16 (violencia vicaria digital), *body-shaming* explícito y recursos de IA sintética, suplantación y narrativas importadas.
- 1.1 (17-11-2026): se agregan N17 (insulto misógino genérico), N18 (LGBTIQ+fobia) y N19 (deshumanización por acusación de ser IA). Las tres surgieron de los datos del estudio de EE.UU. 2026, porque los subagentes las codificaban como N99. Análisis con v1.0 hechos antes de esta fecha: los casos N99 se recodifican en la auditoría.

## Definición de trabajo

**Violencia de género facilitada por tecnologías:** cualquier acto cometido, asistido, agravado o amplificado mediante tecnologías digitales que cause o pueda causar daño físico, sexual, psicológico, social, político o económico (ONU Mujeres, 2025). La desinformación de género es una de sus formas.

**Desinformación de género:** contenido falso, engañoso o manipulado que usa el género, la sexualidad o la identidad de género para desacreditar, intimidar o excluir a mujeres y personas LGBTIQ+ de la vida pública, o para instalar pánico moral sobre igualdad de género. Incluye ataques que mezclan una afirmación verificable falsa con estereotipos de género. Un insulto misógino sin afirmación de hecho **no** es desinformación en sentido estricto, pero es relevante para el observatorio: se codifica como `ataque_sin_afirmacion_verificable`.

## 1. Relevancia

- `relevante: true` cuando el contenido toca género, sexualidad, identidad de género, o ataca a una mujer o a una persona LGBTIQ+ por esas razones. También cuando **desmiente** o contrarresta esas narrativas, porque se codifica como `contra_narrativa`.
- `relevante: false` en cualquier otro caso. Aun así se escribe el JSON con `motivo_relevancia`, porque los no relevantes también cuentan en la cobertura.

## 2. Narrativas (`narrativas`, una o varias)

| Código | Narrativa | Señales típicas |
|---|---|---|
| N01 | **Incompetencia / no apta** | "Histérica", "emocional", "no sabe nada", "no está preparada", o la idea de que llegó por cuota o por diversidad y no por mérito |
| N02 | **Sexualización y cuerpo** | Insinuaciones sexuales, imágenes íntimas o deepfakes sexuales, "se acostó con…", y *body-shaming*: peso, ropa o apariencia usados para descalificar ("gorda", "fea", "ugly") |
| N03 | **Moralidad y vida privada** | "Mala madre", sin hijos como defecto, infidelidad, promiscuidad, vida familiar usada para descalificarla |
| N04 | **Identidad de género cuestionada** | Afirmar que una mujer "en realidad es hombre" (*transvestigation*), análisis de su cuerpo para "probarlo" |
| N05 | **"Ideología de género" y niñez** | Adoctrinamiento escolar, "quieren sexualizar a los niños", educación sexual presentada como amenaza |
| N06 | **Derechos reproductivos con falsedades** | Afirmaciones falsas sobre aborto, anticoncepción o leyes ("aborto hasta el noveno mes", "venden órganos") |
| N07 | **Feminismo como amenaza o conspiración** | El feminismo destruye la familia o a los hombres, es financiado por élites o globalistas, es "marxismo cultural" |
| N08 | **Personas trans como amenaza** | Baños, cárceles, deporte, delitos atribuidos, "contagio social" |
| N09 | **Títere / controlada** | Manejada por un hombre (pareja, padre, jefe político) o por poderes ocultos, sin agencia propia |
| N10 | **Negación de la violencia de género** | "Las denuncias son falsas", el femicidio "no existe", victimización invertida |
| N11 | **Ilegitimidad electoral con marco de género** | Fraude, trampa o ilegitimidad atribuida a una candidata con argumentos de género |
| N12 | **Interseccional** | Género combinado con raza, origen, migración, religión o clase (por ejemplo *misogynoir* o xenofobia) |
| N13 | **Amenaza e incitación** | Amenazas explícitas o veladas, llamados a acosar o a hacer *doxxing*, violencia deseada |
| N14 | **Edadismo y capacidad cognitiva** | La edad o la salud mental usadas para descalificar: "vieja", "senil", "tiene demencia", "está loca" presentado como diagnóstico, videos editados para que parezca confundida |
| N15 | **Criminalización y corrupción** | Acusaciones de delitos o corrupción sin respaldo, asociación con narcotráfico, crimen o fraude ("ladrona", "corrupta", "criminal"). Combínalo con N11 si es fraude electoral |
| N16 | **Violencia vicaria digital** | Ataques contra la candidata a través de sus hijos, hijas, pareja o familia, como amenazas, exposición o burla, para forzar su autocensura o su retiro (Ananías Soto, Vergara y Luza, 2026) |
| N17 | **Insulto misógino genérico** | Insulto por ser mujer, sin otra narrativa: "bitch", "perra", "zorra", "hdp" dirigido a ella. Si además hay sexualización (N02) o incapacidad (N01), se codifican también |
| N18 | **LGBTIQ+fobia** | Ataques por orientación sexual o identidad de género (lesbofobia, homofobia, bifobia, transfobia) contra la persona o su entorno. Si se afirma que una mujer "es hombre", usar N04 |
| N19 | **Deshumanización por acusación de ser IA** | Afirmar o insinuar que una mujer real "no es humana": que es un robot, IA, alienígena, reptiliana o un deepfake, usualmente con imágenes deformadas o burlas a su apariencia. Es lo inverso del deepfake: niega la realidad de una mujer real. Nombre provisorio, a validar por la investigadora |
| N99 | **Emergente** | Patrón que no encaja en N01 a N19: descríbelo en `narrativa_emergente` |

**Contranarrativas y verificaciones:** cuando el contenido desmiente o informa sobre una narrativa, se codifica igual **la narrativa a la que responde** dentro de `narrativas`, con su cita, y se marca `postura_autor: "desmiente"` o `"neutral"`. Así se puede medir qué narrativas reciben respuesta y cuáles circulan sin réplica. Los conteos separan "promueve" de "desmiente".

Cada narrativa asignada lleva **al menos una cita textual** como evidencia, copiada **exactamente** del texto, de la transcripción o de un comentario, sin corregir ortografía ni traducir dentro de `cita`. La traducción va en `traduccion_es`. Las citas se verifican de forma automática contra el registro: una cita inventada o parafraseada se marca como no encontrada y se reporta como posible alucinación.

**Simetría:** cuando se comparan mujeres y hombres, el mismo término se codifica con el mismo criterio en ambos grupos. Si «títere» o «puppet» cuenta como N09 contra una candidata, se marca también cuando apunta a un candidato, y la diferencia se discute en el análisis. Si ya se codificó de forma asimétrica, el reporte muestra el resultado con y sin esos casos.

## 3. Tipo de contenido (`tipo_contenido`, uno)

- `falso_verificable`: afirma un hecho comprobable que es falso. Indica cómo se sabe en `notas`; si no lo sabes con certeza, no uses esta categoría.
- `enganoso_descontextualizado`: material real usado fuera de contexto, recortado o con un título que lo tergiversa.
- `manipulado_o_sintetico`: imagen, audio o video editado o generado con IA. Indica los indicios en `notas`.
- `malinformacion`: información **verdadera** usada para dañar, como datos personales, direcciones o información privada o familiar expuesta (*doxxing*), o datos públicos sacados de contexto para acosar.
- `ataque_sin_afirmacion_verificable`: insulto, burla o estereotipo, sin un hecho que se pueda chequear.
- `satira_humor`: sátira evidente. Puede reproducir narrativas igual, así que también se codifican.
- `informativo_verificacion`: noticia o chequeo que informa sobre la narrativa sin promoverla.
- `contra_narrativa`: desmiente o responde a la narrativa.
- `no_relevante`

Si no puedes saber si algo es falso porque requeriría verificación externa, usa la categoría más prudente (`ataque_sin_afirmacion_verificable` o `enganoso_descontextualizado`), baja la `confianza` y anótalo en `notas`. No afirmes falsedad sin base.

## 4. Blanco del ataque (`blanco`)

- `tipo`: `candidata`, `autoridad`, `periodista`, `activista`, `figura_publica`, `grupo_colectivo`, `mujeres_en_general`, `personas_lgbtiq`, `otro` o `ninguno`.
- `nombre`: solo si es persona pública o colectivo. Para personas privadas escribe `"persona privada"`.
- `es_publico`: `true` o `false`.

## 5. Emocionalidad (`emociones`)

Es la emoción que **el contenido expresa o busca provocar**, no la que siente quien analiza.

- `principal` (una): `ira`, `miedo`, `asco`, `desprecio_burla`, `tristeza`, `alegria_orgullo`, `sorpresa`, `esperanza` o `neutral`
- `secundarias`: lista, puede ir vacía.
- `intensidad`: 1 (leve), 2 (marcada) o 3 (extrema).
- `evidencia`: cita textual breve o descripción del tono, como "tono burlón con risas de fondo".

**Respuesta del público** (`respuesta_comentarios`): solo si el registro trae comentarios. Indica la emoción predominante en los comentarios, cuántos leíste y si mayoritariamente apoyan, rechazan o están divididos frente a la narrativa.

## 6. Recursos (`recursos`, lista)

`humor_burla`, `sexualizacion`, `body_shaming`, `imagen_manipulada_o_ia`, `audio_sintetico_ia` (voz clonada o audio generado), `edicion_enganosa` (cortes que cambian el sentido), `suplantacion_identidad` (cuentas falsas o duplicadas de la candidata), `descontextualizacion`, `teoria_conspirativa`, `llamado_a_la_accion`, `deshumanizacion`, `apelacion_familia_ninos`, `apelacion_religiosa`, `testimonio_falso_o_anecdota`, `dato_o_estadistica_falsa`, `uso_de_audio_viral`, `codigo_o_eufemismo` (*dog whistles*, emojis codificados), `narrativa_importada` (marcos globales reciclados como "globalistas", "Agenda 2030" o "Soros"), `doxxing`

## 7. Postura del autor (`postura_autor`)

`promueve`, `cuestiona`, `neutral` o `desmiente`

## 8. Esquema JSON de salida (uno por registro)

```json
{
  "id": "7412345678901234567",
  "lote": "lote_1",
  "leido_completo": true,
  "fuentes_leidas": ["texto", "transcripcion", "comentarios"],
  "relevante": true,
  "motivo_relevancia": "Ataca a una candidata cuestionando su capacidad con estereotipos de género",
  "narrativas": [
    {"codigo": "N01", "etiqueta": "Incompetencia / no apta",
     "evidencia": [{"cita": "she is too emotional to lead", "fuente": "transcripcion", "traduccion_es": "es demasiado emocional para liderar"}]}
  ],
  "narrativa_emergente": null,
  "tipo_contenido": "ataque_sin_afirmacion_verificable",
  "blanco": {"tipo": "candidata", "nombre": "Nombre Apellido", "es_publico": true},
  "emociones": {"principal": "desprecio_burla", "secundarias": ["ira"], "intensidad": 2, "evidencia": "risas y tono sarcástico"},
  "recursos": ["humor_burla"],
  "postura_autor": "promueve",
  "respuesta_comentarios": {"analizado": false, "n_leidos": 0, "emocion_predominante": null, "postura_publico": null},
  "confianza": "media",
  "notas": ""
}
```

Si `relevante` es `false`, deja `narrativas: []`, `tipo_contenido: "no_relevante"` y el resto en valores vacíos o nulos. Si un registro no tiene transcripción, por ejemplo porque no tiene voz o falló la descarga, analiza el texto y los hashtags, deja `fuentes_leidas` sin `"transcripcion"` y baja la confianza.

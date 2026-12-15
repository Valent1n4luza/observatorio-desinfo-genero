# Observatorio Digital de Desinformación de Género y Elecciones

Una *skill* para asistentes de inteligencia artificial de código que ayuda a monitorear y analizar desinformación y violencia de género en redes sociales. Cada paso queda registrado, para que otra persona pueda revisarlo y repetirlo.

**Panel con los resultados del primer estudio:** https://observatorio.amaranta.ong

## ¿Qué es una skill?

Es una carpeta con instrucciones y pequeños programas que le enseña a un asistente de IA a hacer un trabajo paso a paso, siempre de la misma forma. Funciona como una receta: tú pides la tarea con tus palabras, y la IA sigue el método, te pide permiso antes de cada fase y deja registro de todo lo que hace.

El formato es abierto: lo leen los asistentes de IA de código que trabajan con skills, como Claude Code. Esta skill se desarrolló y se probó en Claude Code. En otros asistentes debería funcionar, pero algunos pasos, como repartir el trabajo entre varios subagentes, pueden cambiar.

La creó **Valentina Luza Carrión** (ONG Amaranta) como proyecto final del programa LMDP 2026 de Digital Democracy Institute of the Americas (DDIA).

> **In English:** a skill for AI coding assistants for auditable, replicable monitoring of gendered disinformation on social media. The workflow and docs are in Spanish. To install it, copy the `observatorio-desinfo-genero` folder into your assistant's skills folder (in Claude Code, `~/.claude/skills/`).

## Qué hace

1. Te ayuda a definir el escenario: país, fechas, pregunta y límites.
2. Recolecta publicaciones públicas con Apify, siempre mostrando el costo y pidiendo tu autorización. También acepta tus propios datos en CSV.
3. Transcribe videos en tu computador.
4. Reparte el material entre varios subagentes de IA, que lo clasifican con un mismo libro de códigos.
5. Comprueba que cada cita usada como evidencia exista en el texto original.
6. Prepara planillas para que una persona audite el trabajo de la IA.
7. Genera un Excel y un panel, y guía la escritura del reporte.

## Qué necesitas

| Qué | Para qué | ¿Obligatorio? |
|---|---|---|
| Un asistente de IA de código que lea skills (probada en [Claude Code](https://claude.com/claude-code)) | Ejecutar la skill | Sí |
| [Python 3.10 o superior](https://www.python.org/downloads/) | Los scripts | Sí |
| [ffmpeg](https://ffmpeg.org/download.html) | Sacar el audio de los videos | Solo si vas a transcribir |
| Cuenta de [Apify](https://apify.com) | Recolectar datos de redes sociales. Tiene costo | No, si usas tus propios datos |

## Instalación paso a paso

### 1. Descarga la skill

En esta página, toca el botón verde **Code** y después **Download ZIP**. Descomprime el archivo.

Si usas git:

```bash
git clone https://github.com/Valent1n4luza/observatorio-desinfo-genero.git
```

### 2. Copia la carpeta a tus skills

Dentro de lo que descargaste hay una carpeta llamada `observatorio-desinfo-genero`, que contiene el archivo `SKILL.md`. Copia **esa carpeta completa** en la carpeta de skills de tu asistente. En Claude Code es esta:

- **Windows:** `C:\Users\TU-USUARIO\.claude\skills\`
- **Mac y Linux:** `~/.claude/skills/`

Si la carpeta `skills` no existe, créala. Al final debe quedar así:

```
.claude/skills/observatorio-desinfo-genero/SKILL.md
```

### 3. Instala las librerías

Abre una terminal dentro de esa carpeta y ejecuta:

```bash
pip install -r requirements.txt
```

Para transcribir videos, instala además:

```bash
pip install -r requirements-transcripcion.txt
```

### 4. Configura Apify (opcional)

1. Crea una cuenta en [apify.com](https://apify.com) y copia tu clave desde **Settings → API & Integrations**.
2. Crea la carpeta `Documents/Observatorio-Desinformacion-Genero` dentro de tu carpeta de usuario.
3. Dentro, crea un archivo llamado `.env` con esta línea:

```
APIFY_TOKEN=pega_aqui_tu_clave
```

Esa clave permite gastar el saldo de tu cuenta. No la compartas ni la subas a internet.

### 5. Comprueba que todo funciona

```bash
python scripts/check_setup.py
```

Te dirá qué está listo y qué falta. Dos avisos pueden aparecer como «FALTA» sin ser un problema: `APIFY_TOKEN`, si vas a usar tus propios datos, y `faster_whisper`, si no vas a transcribir videos.

### 6. Úsala

Abre tu asistente de IA y escríbele con tus palabras, por ejemplo:

> Quiero monitorear desinformación de género contra candidatas en mi país.

En Claude Code también puedes llamarla directamente con `/observatorio-desinfo-genero`. El asistente te irá preguntando y pedirá tu autorización antes de cada fase.

## Pruébala sin gastar

La carpeta [`ejemplo`](ejemplo) trae publicaciones **inventadas**. Pídele a Claude:

> Crea un escenario de prueba e importa el archivo ejemplo/publicaciones_ficticias.csv.

Los subagentes consumen el uso de tu plan de IA, pero no se gasta nada en Apify.

## Qué tan replicable es

- **Se repite igual:** los parámetros, las muestras al azar (con semilla), los filtros, la verificación de citas y los conteos hechos sobre los mismos archivos.
- **Puede cambiar:** los resultados de una búsqueda nueva, porque las plataformas borran y reordenan contenido, y la clasificación de la IA, que no siempre responde lo mismo.

Por eso la skill guarda los datos originales con su huella SHA-256, deja una bitácora y pide una auditoría humana.

## Lo que aprendimos al usarla

- **Aplica los mismos códigos a mujeres y hombres.** En nuestro estudio, «títere» se codificó como narrativa de género contra ellas y como ataque político contra ellos. Eso agrandaba la diferencia, y tuvimos que calcular el resultado con y sin esos casos.
- **Revisa los topes de búsqueda.** Si una búsqueda llega al máximo, puede cubrir solo los últimos días.
- **No todo ataque es desinformación.** Un insulto no se puede desmentir. Sepáralo del contenido falso.
- **La IA falla más en los ataques de género ambiguos.** Esa categoría necesita revisión humana.

## Uso responsable

- Trabaja solo con contenido público y respeta las condiciones de cada plataforma y las leyes de tu país.
- No publiques nombres ni cuentas de personas privadas.
- Las señales de coordinación son pistas para investigar, no pruebas.
- El material puede ser violento. Cuida a quienes lo revisan.
- No uses esta herramienta para vigilar, acosar o exponer a personas.

## Qué hay en el repositorio

```
observatorio-desinfo-genero/   la skill: es la carpeta que se instala
├── SKILL.md                   instrucciones que sigue Claude
├── references/                libro de códigos, guía de Apify y del reporte
├── scripts/                   programas en Python
├── assets/                    plantillas
└── evals/                     pruebas con datos inventados
ejemplo/                       publicaciones ficticias para practicar
```

Los datos del estudio sobre Estados Unidos no están aquí, porque incluyen publicaciones de personas privadas.

## Cómo citar

Luza Carrión, V. (2026). *Observatorio Digital de Desinformación de Género y Elecciones: skill para asistentes de IA* [software]. ONG Amaranta. https://github.com/Valent1n4luza/observatorio-desinfo-genero

El libro de códigos incluye la violencia vicaria digital: Ananías Soto, C., Vergara, K. y Luza, V. (2026). Violencia vicaria digital en Chile: ¿otra violencia facilitada por tecnología? *ACADEMO*, 13(1). https://doi.org/10.30545/academo.2026.n1.1397

## Licencia

El código usa la licencia [MIT](LICENSE). El libro de códigos y la documentación usan [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es): puedes usarlos y adaptarlos si das crédito.

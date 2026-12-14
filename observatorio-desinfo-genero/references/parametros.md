# parametros.json: qué significa cada campo

| Campo | Qué es | Ejemplo |
|---|---|---|
| `plataforma` | Por ahora `tiktok` | `"tiktok"` |
| `busquedas` | Consultas de búsqueda en TikTok. Cada una es una búsqueda aparte (OR). Frases cortas, como las escribiría alguien en la app | `["kamala hysterical", "candidata feminista"]` |
| `hashtags` | Hashtags sin `#`. Cada uno es una búsqueda aparte | `["genderideology", "ideologiadegenero"]` |
| `perfiles` | Cuentas a monitorear (sin `@`). Útil para cuentas ya conocidas | `["cuenta_x"]` |
| `resultados_por_busqueda` | Máximo de videos por búsqueda, hashtag o perfil. Determina el costo | `30` |
| `fecha_desde` / `fecha_hasta` | `AAAA-MM-DD`. Se pasan a Apify, que cobra extra por este filtro, y se vuelven a aplicar localmente | `"2026-10-01"` |
| `idiomas_esperados` | Para orientar a Whisper y al análisis. No filtra | `["en", "es"]` |
| `filtro_booleano` | Se aplica después de descargar y transcribir, sobre texto, hashtags y transcripción | ver abajo |
| `comentarios_por_video` | 0 = no bajar comentarios. Más de 0 permite analizar la respuesta emocional del público, pero multiplica el costo | `20` |
| `presupuesto_max_usd` | Tope total del escenario, acumulado entre ejecuciones | `3.0` |
| `pais_proxy` | Código de país para que TikTok muestre resultados como si se buscara desde ahí (`US`, `BR`). Vacío = por defecto | `"US"` |

## Filtro booleano

- Operadores: `AND`, `OR`, `NOT` (también `Y`, `O`, `NO`) y paréntesis.
- `"frase exacta"` entre comillas.
- Comodín final `*`: `feminis*` encuentra feminista, feminismo y feminists.
- Ignora mayúsculas y tildes. Dos términos sin operador se unen con AND.
- Probar antes: `python scripts/filtro.py "(candidata OR congresswoman) AND NOT receta" "texto de prueba"`

Ejemplo para EE.UU.:
```
(candidate OR congresswoman OR senator OR "vice president" OR governor OR she OR her) AND (hysterical OR emotional OR unfit OR "diversity hire" OR "dei hire" OR groomer OR "gender ideology" OR "is a man" OR feminis*)
```

## Consejos para elegir búsquedas

- Parte por lo que la usuaria ya vio (`escenario.md`, conocimiento previo): son las mejores semillas.
- Mezcla términos del ataque ("diversity hire") y nombres de actores públicos ("<nombre> + palabra"), porque los primeros traen narrativa y los segundos traen alcance.
- Haz una ronda piloto chica (5 búsquedas × 10 resultados, unos US$0,10), revisa qué llegó y ajusta antes de la ronda grande. Los hashtags y audios que aparezcan en el piloto son buenas semillas nuevas.
- Registra en `escenario.md` por qué se eligió cada búsqueda: eso es parte de la metodología.

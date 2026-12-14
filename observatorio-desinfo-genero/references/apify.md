# Apify: cuenta, clave y actores

## Crear la cuenta y la clave (una vez)

1. Crear una cuenta en https://apify.com (plan gratuito, sin tarjeta, con unos US$5 de crédito al mes al momento de escribir esto).
2. Ir a **Settings → API & Integrations** y copiar el **Personal API token**.
3. Crear el archivo `<carpeta-de-usuario>/Documents/Observatorio-Desinformacion-Genero/.env` con una sola línea:
   ```
   APIFY_TOKEN=apify_api_xxxxxxxxxxxxxxxx
   ```
4. Comprobar con `python scripts/check_setup.py`: debe decir `[ok] APIFY_TOKEN encontrado`.

La clave da acceso a gastar el crédito de la cuenta. No se pega en chats, reportes ni dentro de la skill. Si la usuaria la pega en la conversación, guárdala en el `.env` y recomiéndale rotarla después.

## Cómo se conectan los scripts

`run_apify.py` usa la API REST directamente, sin librerías extra:

- `POST https://api.apify.com/v2/acts/<usuario>~<actor>/runs?maxTotalChargeUsd=<tope>&maxItems=<n>` con el input JSON en el cuerpo y `Authorization: Bearer <token>`. `maxTotalChargeUsd` es el tope duro: Apify corta la ejecución al llegar a ese gasto.
- `GET /v2/actor-runs/<runId>` cada 15 s hasta que `status` deje de ser `READY` o `RUNNING`.
- `GET /v2/datasets/<defaultDatasetId>/items?format=json&clean=true` para traer los resultados.
- El costo real se lee de `usageTotalUsd` del run y queda en la bitácora.

## TikTok: `clockworks/tiktok-scraper` (implementado)

Cobra por resultado, desde unos US$1,70 por 1.000 resultados. Los filtros de fecha, la descarga de videos, los subtítulos y las funciones de IA del actor se cobran como eventos extra. Por eso los videos se bajan gratis en el PC con yt-dlp y se transcriben con Whisper local.

Campos de entrada usados: `searchQueries`, `hashtags`, `profiles`, `resultsPerPage`, `profileSorting`, `oldestPostDateUnified`, `newestPostDate`, `commentsPerPost`, `proxyCountryCode` y `shouldDownload*` en `false`.

Campos de salida usados: `id`, `text`, `textLanguage`, `createTimeISO`, `webVideoUrl`, `authorMeta{name,nickName,verified,fans,following,video,signature,privateAccount,id}`, `musicMeta{musicId,musicName,musicAuthor,musicOriginal}`, `videoMeta{duration}`, `playCount`, `diggCount`, `shareCount`, `commentCount`, `collectCount`, `hashtags[{name}]`, `mentions`, `isAd`, `isSponsored`, `isSlideshow`, `searchQuery`, `input` y `commentsDatasetUrl`. Los items con error traen `error` y `errorCode` (`NOT_FOUND`, `PROFILE_PRIVATE`, `FILTER_NO_PASS`, `INVALID_INPUT`).

La búsqueda de TikTok no entiende operadores booleanos. Cada consulta es una búsqueda aparte (equivale a OR). Los AND y NOT se aplican después con `filtro.py`.

## Otras plataformas (investigadas, sin implementar)

Para agregarlas: un script `run_apify.py`-like que guarde en `01_crudo/<plataforma>_*.json`, y una normalización en `prepare_records.py` al mismo esquema de registro.

**X / Twitter: `xquik/x-tweet-scraper`** (unos US$0,15 por 1.000 tweets entregados)
- Entrada: `searchTerms` o `twitterContent` (con operadores de búsqueda de X como `lang:`, `since:`, `until:`, `min_faves:`, `filter:media`), `twitterHandles`, `startUrls`, `maxItems`, `queryType` (`Latest`, `Top` o `Latest + Top`), `lang`, `since` y `until`, `tweetTypes.excludeReplies`, `excludeRetweets` y `excludeQuotes`, `outputPreset` (`flat`).
- Salida: `id`, `text`, `createdAt`, `likeCount`, `retweetCount`, `replyCount`, `quoteCount`, `viewCount`, `url`, `authorUsername`, `authorFollowers`, `author{...}`, `lang`, `isRetweet`, `isReply`, `isQuoteStatus`, `conversationId`, `mediaUrls`, `videoUrls`, `quoted_tweet`.
- X sí acepta operadores booleanos en la búsqueda (`OR`, `-palabra`, comillas).

**Reddit: `trudax/reddit-scraper-lite`** (unos US$3,40 por 1.000 resultados; la página reportaba una tasa de éxito baja)
- Entrada: `searches`, `startUrls` (URLs de subreddits), `searchPosts` y `searchComments`, `sort` (`relevance`, `hot`, `top`, `new`, `comments`), `time` (`hour` a `year`), `postDateLimit`, `maxItems`, `maxComments`, `includeMediaLinks`, `proxy` y `sessionToken` (la cookie `reddit_session`; tratarla como secreto).
- Salida: `dataType` (`post` o `comment`), `id`, `url`, `username`, `title`, `body`, `communityName`, `upVotes`, `numberOfComments`, `createdAt`, `parentId`.

**Threads:** no se investigó todavía. Buscar un actor en Apify Store con `threads scraper` y revisar precio, entrada y salida antes de implementar.

Los precios y los campos cambian: antes de implementar una plataforma, revisa la página del actor.

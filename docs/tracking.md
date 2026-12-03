# Medición de visitas y clics

Documentación técnica de la analítica del sitio.

## Eventos en el código

- Los enlaces salientes llevan `data-track="<target>"` y, si aplica, `data-track-case="<dónde>"`.
  Destinos previstos: `linkedin`, `cv`, `github`, `pbix`, `dashboard`, `video`.
- `src/scripts/track.ts` dispara el evento de GA4 **`click_outbound`** con los parámetros `target`, `case` y `page`.
  También emite `CustomEvent('portfolio:click')` y, si existen, llama a Umami o Plausible.
- **GA4:** el gtag solo se inyecta si existe la variable de entorno `PUBLIC_GA4_ID` (ver `.env.example`).
- **Cloudflare Web Analytics:** el beacon solo se inyecta si existe `PUBLIC_CF_BEACON_TOKEN`.

El contacto del sitio es LinkedIn y la hoja de vida en PDF. No hay correo publicado.

## Consentimiento de cookies

Antes de poner un `PUBLIC_GA4_ID` real en producción hace falta un aviso de consentimiento (Ley 1581 de Colombia y, si hay visitantes de la UE, GDPR). Mientras los identificadores estén vacíos no se carga ningún script de analítica. El código del gtag en `BaseLayout.astro` incluye un comentario `TODO(consentimiento)` como recordatorio.

## Límites de Cloudflare Web Analytics

Según la documentación de Cloudflare (consultada el 3 de diciembre de 2026), Web Analytics **no soporta eventos personalizados ni UTM** (no registra la cadena de consulta). Sí entrega visitas, rutas, países, dispositivos, navegador y **referer**. Las visitas que llegan desde LinkedIn se ven por el referer (`linkedin.com`, `lnkd.in`). Los clics a la hoja de vida, a GitHub o a un PBIX se miden con GA4 (`click_outbound`).

## UTM en los enlaces hacia el sitio

Estos parámetros los registro en los enlaces que publico hacia el portafolio (GA4 sí los lee):

| Dónde va el enlace | Parámetros |
|---|---|
| Perfil de LinkedIn (sitio web) | `utm_source=linkedin&utm_medium=profile&utm_campaign=portafolio-bi` |
| Publicación de LinkedIn sobre un caso | `utm_source=linkedin&utm_medium=post&utm_campaign=caso-1` |
| Firma o hoja de vida | `utm_source=cv` o `utm_source=hv` |
| Mensaje directo de LinkedIn | `utm_source=linkedin&utm_medium=dm` |

Reglas: minúsculas, sin espacios ni tildes, y el mismo `utm_campaign` por caso.

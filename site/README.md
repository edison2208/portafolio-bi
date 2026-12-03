# Sitio del portafolio

Astro 7, Tailwind v4 y MDX. Tipografías: Inter y JetBrains Mono (SIL Open Font License; licencias en `src/assets/fonts/`).

```bash
cd site
npm install
npm run dev        # http://localhost:4321  (en desarrollo también se pueden abrir casos en borrador)
npm run build
npm run preview
```

- **Casos publicados:** AHT/SLA y productividad. El caso de pronóstico de volumen está en `src/content/casos/pronostico-volumen.mdx` con `borrador: true`: no se lista, no se enlaza, y no se construye en producción.
- **Contacto:** LinkedIn (la URL personalizada se actualizará cuando esté lista) y la hoja de vida en PDF. No hay correo en el sitio.
- **Analítica:** `PUBLIC_GA4_ID` y `PUBLIC_CF_BEACON_TOKEN` (ver `.env.example` y `../docs/tracking.md`). Si quedan vacíos, no se carga ningún script. Antes de usar un ID real en producción hace falta un aviso de cookies.
- **Informes interactivos:** cada caso muestra un informe (pestañas, filtros, tarjetas de KPI y gráficos SVG) calculado con los CSV sintéticos del ZIP. Los agregados se generan con `python scripts/build-report-data.py` y quedan en `src/data/report-caso*.json`; el navegador solo los lee. Los gráficos tienen resumen en texto y tabla de datos.
- **Vista previa:** todas las páginas llevan `noindex, nofollow`, `public/robots.txt` con `Disallow: /`, `public/_headers` con `X-Robots-Tag` y un aviso fijo «Versión preliminar · tableros de ejemplo». No hay sitemap.
- **Capturas y PBIX:** todavía no están en el repositorio; los botones de walkthrough y PBIX están desactivados hasta que los publique.

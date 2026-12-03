# Portafolio de analista de BI de operaciones

Este repositorio contiene mi portafolio como analista de BI de operaciones (contact center y BPO). Soy John Edison Zapata, de Medellín.

Todo lo que se ve en los casos usa **datos sintéticos**: no hay información de ningún empleador ni de una operación real. Cada caso incluye un informe interactivo calculado con esos mismos datos. Los archivos de Power BI y el video walkthrough se irán añadiendo a medida que los publique.

Este sitio es una versión preliminar y no está indexado por buscadores.

## Qué hay aquí

| Carpeta | Contenido |
|---|---|
| `site/` | Sitio web (Astro, Tailwind y MDX): casos con informes interactivos, código SQL/DAX y página de inicio. `site/scripts/build-report-data.py` recalcula los agregados de los informes a partir del ZIP de datos |
| `data-generator/` | Script en Python que genera el esquema estrella sintético (opcional; sirve para auditar o regenerar los CSV) |
| `entregables/john-zapata-datos-sinteticos-v1.zip` | Dataset de 90 días ya generado (CSV en UTF-8 con BOM) y diccionario de datos en español |
| `entregables/john-zapata-powerbi-theme.json` | Tema de Power BI Desktop alineado con los colores del sitio |
| `docs/tracking.md` | Cómo está instrumentada la analítica (GA4 y Cloudflare Web Analytics) |

Los dos casos publicados en el sitio son:

1. AHT, nivel de servicio (SLA 80/20) y abandono, por cola y por franja.
2. Productividad de agentes: ocupación, adherencia y shrinkage.

Hay un tercer caso en borrador (`pronóstico de volumen` / Erlang C) que no se lista, no se enlaza y no entra al sitio en producción.

## Cómo ver el sitio en local

```bash
cd site
npm install
npm run dev        # http://localhost:4321
npm run build
npm run preview
```

Para regenerar los CSV (no es necesario para usar el portafolio):

```bash
cd data-generator
pip install -r requirements.txt
python generate.py
python validate.py
```

La corrida por defecto cubre del 1 de enero al 31 de marzo de 2026, con semilla 42. El ZIP de `entregables/` ya trae esa misma corrida.

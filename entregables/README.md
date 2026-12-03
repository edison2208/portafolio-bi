# Archivos de entrega

Material que no se genera al construir el sitio.

| Archivo | Qué es |
|---|---|
| `john-zapata-datos-sinteticos-v1.zip` | Ocho CSV de un contact center sintético (enero–marzo de 2026, semilla 42) y el diccionario de datos en español. Pesa unos 3,6 MB. Los CSV sueltos no están versionados (el de intervalos llega a 18 MB); el ZIP sí. |
| `john-zapata-powerbi-theme.json` | Tema de Power BI Desktop (Vista → Temas → Examinar temas) con la paleta del sitio. |

Para usar los datos en Power BI Desktop basta con descomprimir el ZIP e importar los CSV (UTF-8 con BOM). El script de `data-generator/` es opcional y sirve para auditar o volver a generar la misma corrida.

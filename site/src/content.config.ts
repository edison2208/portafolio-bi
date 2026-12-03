import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const casos = defineCollection({
  loader: glob({ pattern: '**/*.mdx', base: './src/content/casos' }),
  schema: z.object({
    titulo: z.string(),
    resumen: z.string(),
    orden: z.number(),
    etiquetas: z.array(z.string()).default([]),
    herramientas: z.array(z.string()).default([]),
    /** Borrador: no se lista, no se enlaza y NO se construye en producción (solo en dev o con PUBLIC_SHOW_DRAFTS=1). */
    borrador: z.boolean().default(false),
    /** Estado para la tarjeta. */
    estado: z.enum(['mvp', 'borrador']).default('mvp'),
    /** KPIs de la tarjeta (todos ficticios). */
    kpis: z.array(z.object({ etiqueta: z.string(), valor: z.string() })).default([]),
    /** Recursos del tablero (captura, walkthrough y PBIX cuando existan). */
    tablero: z
      .object({
        imagen: z.string().optional(),   // ej. /media/caso-1-resumen.png
        video: z.string().optional(),    // ej. /media/caso-1-walkthrough.mp4 o URL de embed
        pbix: z.string().optional(),     // ej. /pbix/caso-1-aht-sla.pbix
        alt: z.string().default('Captura del tablero (pendiente)'),
      })
      .default({ alt: 'Captura del tablero (pendiente)' }),
  }),
});

export const collections = { casos };

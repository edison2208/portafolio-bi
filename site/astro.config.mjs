// @ts-check
import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import tailwindcss from '@tailwindcss/vite';

// Vista previa: sin sitemap y con noindex. URL provisional hasta tener el subdominio de Pages o un dominio propio.
export default defineConfig({
  site: 'https://portafolio-john.pages.dev',
  integrations: [
    mdx(),
  ],
  vite: { plugins: [tailwindcss()] },
  // El resaltado de los bloques de código se hace en <CodeTabs /> con Shiki directamente
  // (SQL / DAX / M). Esto solo cubre los bloques ``` normales dentro del MDX.
  markdown: {
    shikiConfig: { themes: { light: 'github-light', dark: 'github-dark' }, defaultColor: false },
  },
});

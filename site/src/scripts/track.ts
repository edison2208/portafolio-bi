/**
 * Clics salientes: cualquier [data-track="<target>"] dispara `click_outbound`.
 * Parámetros: target, case, page.
 *
 *   <a href="..." data-track="linkedin" data-track-case="hero">
 *
 * Targets: linkedin | cv | github | pbix | dashboard | video
 *
 * GA4 solo recibe el evento si el gtag está cargado (PUBLIC_GA4_ID).
 * TODO(consentimiento): no activar GA4 en producción hasta el banner de cookies.
 */
type Payload = { target: string; case: string; page: string };

function send(p: Payload) {
  window.dispatchEvent(new CustomEvent('portfolio:click', { detail: p }));
  const w = window as any;
  try {
    w.gtag?.('event', 'click_outbound', p);
    w.umami?.track?.('click_outbound', p);
    w.plausible?.('click_outbound', { props: p });
  } catch {
    /* un fallo de analítica nunca debe romper la navegación */
  }
  if (import.meta.env.DEV) console.debug('[track]', p);
}

document.addEventListener(
  'click',
  (e) => {
    const el = (e.target as Element | null)?.closest<HTMLElement>('[data-track]');
    if (!el) return;
    send({
      target: el.dataset.track ?? 'unknown',
      case: el.dataset.trackCase ?? el.dataset.trackLabel ?? '',
      page: location.pathname,
    });
  },
  { capture: true },
);

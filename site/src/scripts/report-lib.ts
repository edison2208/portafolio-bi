// Utilidades compartidas por los informes interactivos (SVG a mano, sin librerías).
export const C = {
  navy: '#1F3350', blue: '#2F6FB0', light: '#5FB0FF', gray: '#5B6775', pale: '#8CC8FF',
  deep: '#16263E', good: '#1F7A4D', soft: '#B8C6D8', bad: '#B42318', grid: '#D5DAE0',
};
const nf = new Intl.NumberFormat('es-CO');
export const n0 = (v: number) => nf.format(Math.round(v));
export const n1 = (v: number) => v.toLocaleString('es-CO', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
export const pct = (v: number) => `${n1(v)} %`;
export const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]!));

export interface Series { name: string; color: string; values: number[] }
export interface BarOpts {
  labels: string[]; series: Series[]; max: number; unit?: string; fmt?: (v: number) => string;
  target?: { value: number | number[]; label: string }; height?: number; ariaLabel: string;
}
/** Barras verticales agrupadas con eje Y, rejilla y línea de meta opcional. */
export function barChart(o: BarOpts): string {
  const W = 560, H = o.height ?? 280, L = 44, R = 12, T = 16, B = 44;
  const pw = W - L - R, ph = H - T - B, fmt = o.fmt ?? n0;
  const y = (v: number) => T + ph - (Math.max(0, v) / o.max) * ph;
  const gw = pw / o.labels.length, bw = Math.min(46, (gw * 0.7) / o.series.length);
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.ariaLabel)}" class="rep-svg">`;
  const ticks = 4;
  for (let i = 0; i <= ticks; i++) {
    const v = (o.max / ticks) * i, yy = y(v);
    s += `<line x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}" stroke="${C.grid}" stroke-width="1"/><text x="${L - 6}" y="${yy + 4}" text-anchor="end" class="rep-tick">${n0(v)}</text>`;
  }
  o.labels.forEach((lb, i) => {
    const cx = L + gw * i + gw / 2, x0 = cx - (bw * o.series.length) / 2;
    o.series.forEach((se, j) => {
      const v = se.values[i], yy = y(v), x = x0 + bw * j;
      s += `<rect x="${x}" y="${yy}" width="${bw - 2}" height="${T + ph - yy}" rx="2" fill="${se.color}"><title>${esc(lb)} · ${esc(se.name)}: ${fmt(v)}${o.unit ?? ''}</title></rect>`;
      s += `<text x="${x + (bw - 2) / 2}" y="${yy - 4}" text-anchor="middle" class="rep-val">${fmt(v)}</text>`;
    });
    s += `<text x="${cx}" y="${H - B + 18}" text-anchor="middle" class="rep-lab">${esc(lb)}</text>`;
    if (o.target) {
      const tv = Array.isArray(o.target.value) ? o.target.value[i] : o.target.value;
      s += `<line x1="${cx - gw * 0.4}" x2="${cx + gw * 0.4}" y1="${y(tv)}" y2="${y(tv)}" stroke="${C.bad}" stroke-width="2" stroke-dasharray="5 3"><title>Meta ${esc(lb)}: ${fmt(tv)}${o.unit ?? ''}</title></line>`;
    }
  });
  if (o.target) s += `<text x="${W - R}" y="${T - 4}" text-anchor="end" class="rep-tick" fill="${C.bad}">- - ${esc(o.target.label)}</text>`;
  const lx = L; let off = 0;
  if (o.series.length > 1) o.series.forEach((se) => {
    s += `<rect x="${lx + off}" y="${H - 14}" width="10" height="10" rx="2" fill="${se.color}"/><text x="${lx + off + 14}" y="${H - 5}" class="rep-tick">${esc(se.name)}</text>`;
    off += 16 + se.name.length * 6.4 + 14;
  });
  return s + '</svg>';
}

export function table(head: string[], rows: (string | number)[][], caption: string): string {
  return `<table class="rep-table"><caption>${esc(caption)}</caption><thead><tr>${head.map((h) => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${
    rows.map((r) => `<tr>${r.map((c, i) => (i === 0 ? `<th scope="row">${esc(String(c))}</th>` : `<td>${esc(String(c))}</td>`)).join('')}</tr>`).join('')}</tbody></table>`;
}

/** Cablea pestañas (role=tablist) con teclado de flechas. */
export function tabs(root: HTMLElement) {
  const btns = [...root.querySelectorAll<HTMLButtonElement>('[role=tab]')];
  const show = (b: HTMLButtonElement, focus = false) => {
    btns.forEach((x) => {
      const on = x === b;
      x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1;
      root.querySelector<HTMLElement>('#' + x.getAttribute('aria-controls'))!.hidden = !on;
    });
    if (focus) b.focus();
  };
  btns.forEach((b, i) => {
    b.addEventListener('click', () => show(b));
    b.addEventListener('keydown', (e) => {
      const k = e.key; let j = -1;
      if (k === 'ArrowRight') j = (i + 1) % btns.length; else if (k === 'ArrowLeft') j = (i - 1 + btns.length) % btns.length;
      else if (k === 'Home') j = 0; else if (k === 'End') j = btns.length - 1;
      if (j >= 0) { e.preventDefault(); show(btns[j], true); }
    });
  });
}

/** Alterna la tabla de datos de cada gráfico. */
export function tableToggles(root: HTMLElement) {
  root.querySelectorAll<HTMLButtonElement>('[data-toggle-table]').forEach((b) => {
    b.addEventListener('click', () => {
      const t = root.querySelector<HTMLElement>('#' + b.getAttribute('aria-controls'))!;
      const open = t.hidden;
      t.hidden = !open; b.setAttribute('aria-expanded', String(open));
      b.textContent = open ? 'Ocultar tabla de datos' : 'Ver tabla de datos';
    });
  });
}
export const $ = <T extends HTMLElement>(root: HTMLElement, sel: string) => root.querySelector<T>(sel)!;
export const kpi = (label: string, value: string, sub: string, state?: 'ok' | 'bad') =>
  `<div class="rep-kpi"><span class="rep-kpi-l">${esc(label)}</span><span class="rep-kpi-v">${esc(value)}</span><span class="rep-kpi-s${state ? ' is-' + state : ''}">${esc(sub)}</span></div>`;

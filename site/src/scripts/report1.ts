import data from '../data/report-caso1.json';
import { C, barChart, esc, kpi, n0, n1, pct, table, tableToggles, tabs, $ } from './report-lib';

type Row = number[]; // [ofrecidas, atendidas, abandonadas, <=20 s, handle, espera]
export function init(root: HTMLElement) {
  const selQ = $<HTMLSelectElement>(root, '[data-sel=cola]'), selM = $<HTMLSelectElement>(root, '[data-sel=mes]');
  const qs = () => (selQ.value === 'all' ? data.colas.map((_, i) => i) : [Number(selQ.value)]);
  const ms = () => (selM.value === 'all' ? [0, 1, 2] : [Number(selM.value)]);
  const sum = (q: number[], m: number[]): Row => {
    const t = [0, 0, 0, 0, 0, 0];
    q.forEach((a) => m.forEach((b) => data.qm[a][b].forEach((v, k) => (t[k] += v))));
    return t;
  };
  const m = (t: Row) => ({ sl: (100 * t[3]) / t[0], aht: t[4] / t[1], asa: t[5] / t[1], ab: (100 * t[2]) / t[0] });

  function render() {
    const Q = qs(), M = ms(), t = sum(Q, M), k = m(t);
    const metaSL = Q.length === 1 ? data.metaSL[Q[0]] : 80;
    $(root, '[data-kpis]').innerHTML =
      kpi('SLA 80/20', pct(k.sl), `meta ${n0(metaSL)} % · ${k.sl >= metaSL ? 'cumple' : (n1(k.sl - metaSL) + ' pp')}`, k.sl >= metaSL ? 'ok' : 'bad') +
      kpi('AHT', `${n0(k.aht)} s`, `ASA ${n1(k.asa)} s`) +
      kpi('Abandono', pct(k.ab), `${n0(t[2])} llamadas`) +
      kpi('Volumen ofrecido', n0(t[0]), `${n0(t[1])} atendidas`);

    // Barras por cola (siempre todas las colas; el filtro de cola resalta la seleccionada en la tabla y el mapa)
    const per = data.colas.map((_, i) => m(sum([i], M)));
    $(root, '[data-chart=aht]').innerHTML = barChart({
      labels: data.colas, series: [{ name: 'AHT (s)', color: C.navy, values: per.map((p) => p.aht) }], max: 700, unit: ' s',
      target: { value: data.metaAHT, label: 'AHT objetivo' }, ariaLabel: 'AHT por cola en segundos, con el objetivo de cada cola',
    });
    $(root, '[data-chart=sl]').innerHTML = barChart({
      labels: data.colas, series: [{ name: 'SL 80/20 (%)', color: C.blue, values: per.map((p) => p.sl) }], max: 100, unit: ' %',
      fmt: n1, target: { value: 80, label: 'Meta 80 %' }, ariaLabel: 'Nivel de servicio por cola, con la meta de 80 por ciento',
    });
    const hi = per.reduce((a, p, i) => (p.aht > per[a].aht ? i : a), 0), lo = per.reduce((a, p, i) => (p.aht < per[a].aht ? i : a), 0);
    const wl = per.reduce((a, p, i) => (p.sl < per[a].sl ? i : a), 0);
    $(root, '[data-sum=aht]').textContent = `AHT por cola: ${data.colas.map((c, i) => `${c} ${n0(per[i].aht)} s`).join(', ')}. El más alto es ${data.colas[hi]} y el más bajo ${data.colas[lo]}.`;
    $(root, '[data-sum=sl]').textContent = `SL por cola: ${data.colas.map((c, i) => `${c} ${n1(per[i].sl)} %`).join(', ')}. ${per.every((p) => p.sl < 80) ? 'Ninguna cola llega a la meta de 80 %; la' : 'La'} más baja es ${data.colas[wl]}.`;
    $(root, '[data-tab=aht]').innerHTML = table(['Cola', 'AHT (s)', 'AHT objetivo (s)'], data.colas.map((c, i) => [c, n0(per[i].aht), data.metaAHT[i]]), 'AHT por cola');
    $(root, '[data-tab=sl]').innerHTML = table(['Cola', 'SL 80/20 (%)', 'Meta (%)'], data.colas.map((c, i) => [c, n1(per[i].sl), 80]), 'Nivel de servicio por cola');

    // Pestaña Colas: tabla completa + barras de abandono
    $(root, '[data-chart=ab]').innerHTML = barChart({
      labels: data.colas, series: [{ name: 'Abandono (%)', color: C.gray, values: per.map((p) => p.ab) }], max: 10, unit: ' %', fmt: n1,
      target: { value: data.metaAband, label: 'Meta de abandono' }, ariaLabel: 'Abandono por cola, con la meta de cada cola',
    });
    const rows = data.colas.map((c, i) => { const tt = sum([i], M); return [c, n0(tt[0]), pct(m(tt).sl), `${n0(m(tt).aht)} s`, `${n1(m(tt).asa)} s`, pct(m(tt).ab)]; });
    $(root, '[data-colas-table]').innerHTML = table(['Cola', 'Ofrecidas', 'SL 80/20', 'AHT', 'ASA', 'Abandono'], rows, 'Indicadores por cola en el periodo seleccionado');
    const ah = per.reduce((a, p, i) => (p.ab > per[a].ab ? i : a), 0);
    $(root, '[data-sum=ab]').textContent = `Abandono por cola: ${data.colas.map((c, i) => `${c} ${n1(per[i].ab)} %`).join(', ')}. El mayor es ${data.colas[ah]}.`;
    $(root, '[data-tab=ab]').innerHTML = table(['Cola', 'Abandono (%)', 'Meta (%)'], data.colas.map((c, i) => [c, n1(per[i].ab), n1(data.metaAband[i])]), 'Abandono por cola');

    heat(Q, M);
  }

  function heat(Q: number[], M: number[]) {
    const nI = data.intervalos.length, o: number[][] = [], w: number[][] = [];
    for (let d = 0; d < 6; d++) {
      o.push(new Array(nI).fill(0)); w.push(new Array(nI).fill(0));
      Q.forEach((q) => M.forEach((mm) => data.hmO[q][mm][d].forEach((v, i) => { o[d][i] += v; w[d][i] += data.hmW[q][mm][d][i]; })));
    }
    const cw = 34, ch = 30, L = 40, T = 22, W = L + nI * cw + 4, H = T + 6 * ch + 4;
    const col = (v: number) => {
      // divergente: <=40 % rojo, 80 % casi blanco, >=90 % verde (paleta del tema)
      if (v >= 80) { const a = Math.min(1, (v - 80) / 12); return mix([245, 247, 250], [31, 122, 77], a * 0.85); }
      const a = Math.min(1, (80 - v) / 40); return mix([245, 247, 250], [180, 35, 24], a * 0.9);
    };
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Mapa de calor del nivel de servicio por día de la semana y franja de 30 minutos" class="rep-svg rep-heat" style="min-width:${W}px">`;
    data.intervalos.forEach((l, i) => { if (i % 2 === 0) s += `<text x="${L + i * cw + cw / 2}" y="14" text-anchor="middle" class="rep-tick">${l}</text>`; });
    const vals: number[][] = [];
    for (let d = 0; d < 6; d++) {
      vals.push([]);
      s += `<text x="${L - 6}" y="${T + d * ch + ch / 2 + 4}" text-anchor="end" class="rep-lab">${data.dias[d]}</text>`;
      for (let i = 0; i < nI; i++) {
        const v = o[d][i] ? (100 * w[d][i]) / o[d][i] : NaN; vals[d].push(v);
        if (Number.isNaN(v)) { s += `<rect x="${L + i * cw}" y="${T + d * ch}" width="${cw - 1}" height="${ch - 1}" rx="2" fill="#E4E7EB"><title>${data.dias[d]} ${data.intervalos[i]} · sin operación</title></rect>`; continue; }
        const bg = col(v); const dark = lum(bg) < 0.45;
        s += `<g><rect x="${L + i * cw}" y="${T + d * ch}" width="${cw - 1}" height="${ch - 1}" rx="2" fill="rgb(${bg.join(',')})"><title>${data.dias[d]} ${data.intervalos[i]} · SL ${n1(v)} % · ${n0(o[d][i])} ofrecidas</title></rect>` +
          `<text x="${L + i * cw + cw / 2}" y="${T + d * ch + ch / 2 + 4}" text-anchor="middle" class="rep-cell" fill="${dark ? '#fff' : C.navy}">${Math.round(v)}</text></g>`;
      }
    }
    $(root, '[data-chart=heat]').innerHTML = s + '</svg>';
    let mn = { v: 101, d: 0, i: 0 }, mx = { v: -1, d: 0, i: 0 };
    vals.forEach((r, d) => r.forEach((v, i) => { if (v < mn.v) mn = { v, d, i }; if (v > mx.v) mx = { v, d, i }; }));
    const day = (d: number) => { const t = [0, 0]; o[d].forEach((x, i) => { t[0] += x; t[1] += w[d][i]; }); return (100 * t[1]) / t[0]; };
    const dd = [0, 1, 2, 3, 4, 5].map(day);
    $(root, '[data-sum=heat]').textContent = `SL por día y franja de 30 minutos (% de llamadas atendidas en 20 s). Mínimo: ${data.dias[mn.d]} ${data.intervalos[mn.i]} con ${n1(mn.v)} %. Máximo: ${data.dias[mx.d]} ${data.intervalos[mx.i]} con ${n1(mx.v)} %. Por día: ${data.dias.map((x, i) => `${x} ${n1(dd[i])} %`).join(', ')}.`;
    $(root, '[data-tab=heat]').innerHTML = table(['Día', ...data.intervalos], data.dias.map((x, d) => [x, ...vals[d].map((v) => (Number.isNaN(v) ? '–' : Math.round(v)))]), 'SL (%) por día y franja de 30 minutos');
  }
  const mix = (a: number[], b: number[], t: number) => a.map((x, i) => Math.round(x + (b[i] - x) * t));
  const lum = (c: number[]) => (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255;

  tabs($(root, '[data-tabs]')); tableToggles(root);
  [selQ, selM].forEach((s) => s.addEventListener('change', render));
  render();
  root.classList.add('is-ready');
}

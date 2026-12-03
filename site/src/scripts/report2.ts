import data from '../data/report-caso2.json';
import { C, barChart, esc, kpi, n0, n1, pct, table, tableToggles, tabs, $ } from './report-lib';

// am[agente][mes] = [programado, conectado, disponible, en_llamada, acw, fuera_adherencia, auxiliar, llamadas]
export function init(root: HTMLElement) {
  const selQ = $<HTMLSelectElement>(root, '[data-sel=cola]'), selM = $<HTMLSelectElement>(root, '[data-sel=mes]'), selT = $<HTMLSelectElement>(root, '[data-sel=turno]');
  const selR = $<HTMLSelectElement>(root, '[data-sel=orden]');
  const ms = () => (selM.value === 'all' ? [0, 1, 2] : [Number(selM.value)]);
  const ok = (a: (typeof data.agentes)[number]) => (selQ.value === 'all' || a[2] === Number(selQ.value)) && (selT.value === 'all' || a[3] === Number(selT.value));
  const acc = (idx: number[], M: number[]) => {
    const t = [0, 0, 0, 0, 0, 0, 0, 0];
    idx.forEach((i) => M.forEach((m) => data.am[i][m].forEach((v, k) => (t[k] += v))));
    return t;
  };
  const met = (t: number[]) => {
    const busy = t[3] + t[4];
    return { occ: (100 * busy) / (busy + t[2]), util: (100 * busy) / t[1], adh: 100 * (1 - t[5] / t[0]), shr: (100 * (t[0] - t[1] + t[6])) / t[0], calls: t[7] };
  };

  function render() {
    const M = ms(), all = data.agentes.map((_, i) => i), sel = all.filter((i) => ok(data.agentes[i]));
    const k = met(acc(sel, M));
    $(root, '[data-kpis]').innerHTML = kpi('Ocupación', pct(k.occ), '(llamada + ACW) / (llamada + ACW + disponible)') +
      kpi('Utilización', pct(k.util), 'sobre el tiempo conectado') + kpi('Adherencia', pct(k.adh), 'tiempo dentro de lo programado') +
      kpi('Shrinkage', pct(k.shr), `${n0(sel.length)} agentes · ${n0(k.calls)} llamadas`);

    // Por cola (respeta mes y turno)
    const byQ = data.colas.map((_, q) => met(acc(all.filter((i) => data.agentes[i][2] === q && (selT.value === 'all' || data.agentes[i][3] === Number(selT.value))), M)));
    $(root, '[data-chart=cola]').innerHTML = barChart({
      labels: data.colas, max: 100, unit: ' %', fmt: n1, ariaLabel: 'Ocupación, adherencia y shrinkage por cola, en porcentaje',
      series: [{ name: 'Ocupación', color: C.navy, values: byQ.map((b) => b.occ) }, { name: 'Adherencia', color: C.blue, values: byQ.map((b) => b.adh) }, { name: 'Shrinkage', color: C.light, values: byQ.map((b) => b.shr) }],
    });
    const hi = byQ.reduce((a, b, i) => (b.occ > byQ[a].occ ? i : a), 0), lo = byQ.reduce((a, b, i) => (b.occ < byQ[a].occ ? i : a), 0);
    $(root, '[data-sum=cola]').textContent = `Ocupación por cola: ${data.colas.map((c, i) => `${c} ${n1(byQ[i].occ)} %`).join(', ')}. La más alta es ${data.colas[hi]} y la más baja ${data.colas[lo]}. Adherencia y shrinkage son parecidos entre colas.`;
    $(root, '[data-tab=cola]').innerHTML = table(['Cola', 'Ocupación (%)', 'Adherencia (%)', 'Shrinkage (%)'], data.colas.map((c, i) => [c, n1(byQ[i].occ), n1(byQ[i].adh), n1(byQ[i].shr)]), 'Productividad por cola');

    // Ranking de agentes
    const rows = sel.map((i) => ({ i, ...met(acc([i], M)), sched: acc([i], M)[0] })).filter((r) => r.sched > 0);
    const key = selR.value as 'adh' | 'occ' | 'calls';
    const asc = key === 'adh';
    rows.sort((a, b) => (asc ? a[key] - b[key] : b[key] - a[key]));
    const top = rows.slice(0, 12);
    const label = { adh: 'Adherencia (%)', occ: 'Ocupación (%)', calls: 'Llamadas atendidas' }[key];
    const vmax = key === 'calls' ? Math.max(1, ...top.map((r) => r.calls)) : 100;
    const vmin = key === 'calls' || !top.length ? 0 : Math.max(0, Math.floor((Math.min(...top.map((r) => r[key])) - 3) / 5) * 5);
    const W = 560, rh = 24, L = 150, H = 12 + top.length * rh + 26;
    const bx = (v: number) => L + ((W - L - 90) * (v - vmin)) / (vmax - vmin);
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Ranking de agentes por ${label.toLowerCase()}" class="rep-svg">`;
    top.forEach((r, j) => {
      const y = 8 + j * rh, x2 = bx(r[key]), nm = data.agentes[r.i][1], txt = key === 'calls' ? n0(r.calls) : n1(r[key]);
      s += `<text x="${L - 8}" y="${y + 14}" text-anchor="end" class="rep-lab">${esc(nm)}</text><rect x="${L}" y="${y + 2}" width="${Math.max(2, x2 - L)}" height="16" rx="2" fill="${asc ? C.bad : C.blue}"><title>${esc(nm)} · ${esc(data.colas[data.agentes[r.i][2]])}: ${txt}</title></rect>` +
        `<text x="${x2 + 6}" y="${y + 14}" class="rep-val rep-val-s">${txt}</text>`;
    });
    const ay = 8 + top.length * rh + 12;
    s += `<text x="${L}" y="${ay}" class="rep-tick">${n0(vmin)}</text><text x="${W - 90}" y="${ay}" text-anchor="end" class="rep-tick">${n0(vmax)}${key === 'calls' ? '' : ' %'} (el eje empieza en ${n0(vmin)})</text>`;
    $(root, '[data-chart=rank]').innerHTML = s + '</svg>';
    const med = rows.length ? [...rows].map((r) => r[key]).sort((a, b) => a - b)[Math.floor(rows.length / 2)] : 0;
    $(root, '[data-sum=rank]').textContent = rows.length ? `${rows.length} agentes. Ordenados por ${label.toLowerCase()} (${asc ? 'de menor a mayor' : 'de mayor a menor'}); se muestran 12. Primero: ${data.agentes[top[0].i][1]} con ${key === 'calls' ? n0(top[0].calls) : n1(top[0][key])}. Mediana del grupo: ${key === 'calls' ? n0(med) : n1(med)}.` : 'Sin agentes en esta selección.';
    $(root, '[data-tab=rank]').innerHTML = table(['Agente', 'Cola', 'Ocupación (%)', 'Adherencia (%)', 'Llamadas'], top.map((r) => [data.agentes[r.i][1], data.colas[data.agentes[r.i][2]], n1(r.occ), n1(r.adh), n0(r.calls)]), `Los 12 primeros agentes por ${label.toLowerCase()}`);

    // Dispersión ocupación (x) vs adherencia (y)
    const SW = 560, SH = 300, SL = 44, ST = 12, SB = 58, SR = 12;
    const xmin = 60, xmax = 85, ymin = 80, ymax = 100;
    const sx = (v: number) => SL + ((Math.min(Math.max(v, xmin), xmax) - xmin) / (xmax - xmin)) * (SW - SL - SR);
    const sy = (v: number) => ST + (1 - (Math.min(Math.max(v, ymin), ymax) - ymin) / (ymax - ymin)) * (SH - ST - SB);
    let d = `<svg viewBox="0 0 ${SW} ${SH}" role="img" aria-label="Dispersión de agentes: ocupación en el eje horizontal y adherencia en el vertical" class="rep-svg">`;
    for (let v = 80; v <= 100; v += 5) d += `<line x1="${SL}" x2="${SW - SR}" y1="${sy(v)}" y2="${sy(v)}" stroke="${C.grid}"/><text x="${SL - 6}" y="${sy(v) + 4}" text-anchor="end" class="rep-tick">${v}</text>`;
    for (let v = 60; v <= 85; v += 5) d += `<text x="${sx(v)}" y="${SH - SB + 16}" text-anchor="middle" class="rep-tick">${v}</text>`;
    d += `<text x="${(SW + SL) / 2}" y="${SH - 24}" text-anchor="middle" class="rep-lab">Ocupación (%)</text><text transform="translate(12 ${SH / 2}) rotate(-90)" text-anchor="middle" class="rep-lab">Adherencia (%)</text>`;
    const qc = [C.navy, C.blue, C.light, C.gray];
    rows.forEach((r) => { d += `<circle cx="${sx(r.occ)}" cy="${sy(r.adh)}" r="3.5" fill="${qc[data.agentes[r.i][2]]}" fill-opacity=".75"><title>${esc(data.agentes[r.i][1])} · ${esc(data.colas[data.agentes[r.i][2]])}: ocupación ${n1(r.occ)} %, adherencia ${n1(r.adh)} %</title></circle>`; });
    data.colas.forEach((c, i) => { d += `<circle cx="${SL + 6 + i * 90}" cy="${SH - 8}" r="4" fill="${qc[i]}"/><text x="${SL + 14 + i * 90}" y="${SH - 4}" class="rep-tick">${esc(c)}</text>`; });
    $(root, '[data-chart=disp]').innerHTML = d + '</svg>';
    const lowAdh = rows.filter((r) => r.adh < 90).length;
    $(root, '[data-sum=disp]').textContent = `Cada punto es un agente (${rows.length}). Ocupación entre ${n1(Math.min(...rows.map((r) => r.occ)))} % y ${n1(Math.max(...rows.map((r) => r.occ)))} %; adherencia entre ${n1(Math.min(...rows.map((r) => r.adh)))} % y ${n1(Math.max(...rows.map((r) => r.adh)))} %. ${n0(lowAdh)} agentes tienen adherencia menor a 90 %.`;
    $(root, '[data-tab=disp]').innerHTML = table(['Agente', 'Cola', 'Ocupación (%)', 'Adherencia (%)'], rows.slice(0, 40).map((r) => [data.agentes[r.i][1], data.colas[data.agentes[r.i][2]], n1(r.occ), n1(r.adh)]), `Primeros 40 agentes de la selección (de ${rows.length})`);

    // Shrinkage por motivo (% del tiempo programado), apilado por cola
    const Q = selQ.value === 'all' ? [0, 1, 2, 3] : [Number(selQ.value)];
    const pal = [C.deep, C.navy, C.blue, C.light, C.pale, C.gray, C.soft, C.good];
    const mot = data.motivos.map((_, j) => Q.map((q) => { let sc = 0, v = 0; M.forEach((m) => { sc += data.rs[q][m][0]; v += data.rs[q][m][1 + j]; }); return (100 * v) / sc; }));
    const BW = 560, BH = Q.length * 40 + 64, BL = 90;
    let b = `<svg viewBox="0 0 ${BW} ${BH}" role="img" aria-label="Shrinkage por motivo y cola, como porcentaje del tiempo programado" class="rep-svg">`;
    const scale = (BW - BL - 50) / 26;
    Q.forEach((q, r) => {
      let x = BL; const y = 8 + r * 40;
      b += `<text x="${BL - 8}" y="${y + 18}" text-anchor="end" class="rep-lab">${esc(data.colas[q])}</text>`;
      data.motivos.forEach((mv, j) => { const w = mot[j][r] * scale; b += `<rect x="${x}" y="${y}" width="${w}" height="26" fill="${pal[j]}"><title>${esc(data.colas[q])} · ${esc(mv)}: ${n1(mot[j][r])} %</title></rect>`; x += w; });
      b += `<text x="${x + 6}" y="${y + 18}" class="rep-val" text-anchor="start">${n1(mot.reduce((a, v) => a + v[r], 0))}</text>`;
    });
    let lx = 0, ly = Q.length * 40 + 16;
    data.motivos.forEach((mv, j) => { if (lx + mv.length * 6.4 + 24 > BW - 10) { lx = 0; ly += 16; } b += `<rect x="${lx + 4}" y="${ly}" width="10" height="10" rx="2" fill="${pal[j]}"/><text x="${lx + 18}" y="${ly + 9}" class="rep-tick">${esc(mv)}</text>`; lx += 30 + mv.length * 6.4; });
    $(root, '[data-chart=shr]').innerHTML = b + '</svg>';
    const tot = data.motivos.map((_, j) => { let sc = 0, v = 0; Q.forEach((q) => M.forEach((m) => { sc += data.rs[q][m][0]; v += data.rs[q][m][1 + j]; })); return (100 * v) / sc; });
    const mx = tot.reduce((a, v, i) => (v > tot[a] ? i : a), 0);
    $(root, '[data-sum=shr]').textContent = `Shrinkage por motivo, colas seleccionadas (% del tiempo programado): ${data.motivos.map((m, j) => `${m} ${n1(tot[j])} %`).join(', ')}. Suma ${n1(tot.reduce((a, v) => a + v, 0))} %. El motivo mayor es ${data.motivos[mx].toLowerCase()}.`;
    $(root, '[data-tab=shr]').innerHTML = table(['Motivo', ...Q.map((q) => data.colas[q] + ' (%)')], data.motivos.map((m, j) => [m, ...mot[j].map(n1)]), 'Shrinkage por motivo (% del tiempo programado)');
  }
  tabs($(root, '[data-tabs]')); tableToggles(root);
  [selQ, selM, selT, selR].forEach((s) => s.addEventListener('change', render));
  render();
  root.classList.add('is-ready');
}

#!/usr/bin/env python3
"""Precalcula los agregados que alimentan los informes interactivos del sitio.

Lee los CSV sintéticos del ZIP de `entregables/` (los mismos del generador) y escribe
`src/data/report-caso1.json` y `src/data/report-caso2.json`. Los números del sitio
(hallazgos, tablas, SQL y DAX) salen de estos mismos datos.

Uso:  python site/scripts/build-report-data.py
"""
import io, json, zipfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ZIP = ROOT / "entregables" / "john-zapata-datos-sinteticos-v1.zip"
OUT = ROOT / "site" / "src" / "data"
PREFIX = "john-zapata-datos-sinteticos-v1/"

zf = zipfile.ZipFile(ZIP)
def read(name):
    return pd.read_csv(io.BytesIO(zf.read(PREFIX + name)), encoding="utf-8-sig")

dq, dd, di = read("dim_queue.csv"), read("dim_date.csv"), read("dim_interval.csv")
da, ds = read("dim_agent.csv"), read("dim_shift.csv")
fi, fad = read("fact_intervals.csv"), read("fact_agent_day.csv")

colas = dq.sort_values("queue_id")
qids = colas.queue_id.tolist()
meses = ["enero", "febrero", "marzo"]
dias = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"]

# ---------- Caso 1 ----------
f = fi.merge(dd[["date_key", "month", "day_of_week", "is_open"]], on="date_key")
f = f[f.is_open == 1]
act = sorted(f.loc[f.offered > 0, "interval_id"].unique().tolist())
lab = di.set_index("interval_id").interval_start
qm = []
for q in qids:
    row = []
    for m in (1, 2, 3):
        s = f[(f.queue_id == q) & (f.month == m)]
        row.append([int(s.offered.sum()), int(s.answered.sum()), int(s.abandoned.sum()),
                    int(s.answered_within_20s.sum()), int(s.handle_time_sec.sum()),
                    int(s.answer_wait_total_sec.sum())])
    qm.append(row)
hmo, hmw = [], []
for q in qids:
    ro, rw = [], []
    for m in (1, 2, 3):
        mo, mw = [], []
        for wd in range(1, 7):
            s = f[(f.queue_id == q) & (f.month == m) & (f.day_of_week == wd)].groupby("interval_id")
            o, w = s.offered.sum(), s.answered_within_20s.sum()
            mo.append([int(o.get(i, 0)) for i in act])
            mw.append([int(w.get(i, 0)) for i in act])
        ro.append(mo); rw.append(mw)
    hmo.append(ro); hmw.append(rw)
c1 = {
    "colas": colas.queue_name.tolist(),
    "meses": meses, "dias": dias,
    "metaSL": [round(float(x) * 100, 1) for x in colas.sla_target_pct],
    "metaAHT": [int(x) for x in colas.aht_target_sec],
    "metaAband": [round(float(x) * 100, 1) for x in colas.abandon_target_pct],
    "intervalos": [lab[i] for i in act],
    "qm": qm, "hmO": hmo, "hmW": hmw,
}
(OUT / "report-caso1.json").write_text(json.dumps(c1, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

# ---------- Caso 2 ----------
g = fad.merge(dd[["date_key", "month"]], on="date_key")
aux = ["aux_break_sec", "aux_lunch_sec", "aux_training_sec", "aux_coaching_sec",
       "aux_meeting_sec", "aux_bathroom_sec", "aux_other_sec"]
g["aux_total"] = g[aux].sum(axis=1)
g["absent"] = g.scheduled_sec - g.logged_in_sec
ag = da.sort_values("agent_id")
agentes, am = [], []
sh_ids = ds.shift_id.tolist()
grp = g.groupby(["agent_id", "month"])[["scheduled_sec", "logged_in_sec", "available_sec", "on_call_sec",
                                         "acw_sec", "out_of_adherence_sec", "aux_total", "calls_handled"]].sum()
for _, a in ag.iterrows():
    agentes.append([a.agent_id, a.agent_name, qids.index(int(a.queue_id)), sh_ids.index(a.shift_id)])
    row = []
    for m in (1, 2, 3):
        if (a.agent_id, m) in grp.index:
            row.append([int(x) for x in grp.loc[(a.agent_id, m)]])
        else:
            row.append([0] * 8)
    am.append(row)
rs = []
for q in qids:
    row = []
    for m in (1, 2, 3):
        s = g[(g.queue_id == q) & (g.month == m)]
        row.append([int(s.scheduled_sec.sum()), int(s.absent.sum())] + [int(s[c].sum()) for c in aux])
    rs.append(row)
c2 = {
    "colas": c1["colas"], "meses": meses, "turnos": ds.shift_name.tolist(),
    "agentes": agentes,
    # [programado, conectado, disponible, en_llamada, acw, fuera_adherencia, auxiliar, llamadas]
    "am": am,
    "motivos": ["Ausentismo y tardanzas", "Pausas", "Almuerzo", "Capacitación", "Coaching", "Reuniones", "Baños", "Otros"],
    # por cola y mes: [programado, ausentismo, pausas, almuerzo, capacitación, coaching, reuniones, baños, otros]
    "rs": rs,
}
(OUT / "report-caso2.json").write_text(json.dumps(c2, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

# ---------- Cifras de control (se imprimen para contrastar con el texto del sitio) ----------
def sl(rows):
    t = [sum(x) for x in zip(*rows)]
    return dict(offered=t[0], answered=t[1], aband=t[2], sl=round(100*t[3]/t[0], 1),
                aht=round(t[4]/t[1]), asa=round(t[5]/t[1], 1), ab=round(100*t[2]/t[0], 1))
print("CASO 1 total:", sl([r for q in qm for r in q]))
for i, n in enumerate(c1["colas"]):
    print(" ", n, sl(qm[i]), "meta", c1["metaSL"][i], c1["metaAHT"][i], c1["metaAband"][i])
for m in range(3):
    print(" mes", meses[m], sl([qm[q][m] for q in range(4)]))
t = g[["scheduled_sec", "logged_in_sec", "available_sec", "on_call_sec", "acw_sec", "out_of_adherence_sec", "aux_total", "calls_handled"]].sum()
busy = t.on_call_sec + t.acw_sec
print("CASO 2 total: occ", round(100*busy/(busy+t.available_sec), 1), "util", round(100*busy/t.logged_in_sec, 1),
      "adh", round(100*(1-t.out_of_adherence_sec/t.scheduled_sec), 1),
      "shr", round(100*(t.scheduled_sec-t.logged_in_sec+t.aux_total)/t.scheduled_sec, 1), "calls", int(t.calls_handled))
for q in qids:
    s = g[g.queue_id == q].sum(numeric_only=True); b = s.on_call_sec + s.acw_sec
    print(" ", colas.set_index("queue_id").queue_name[q], "occ", round(100*b/(b+s.available_sec), 1),
          "adh", round(100*(1-s.out_of_adherence_sec/s.scheduled_sec), 1),
          "shr", round(100*(s.scheduled_sec-s.logged_in_sec+s.aux_total)/s.scheduled_sec, 1))
a = g.groupby("agent_id").sum(numeric_only=True)
a = a[a.scheduled_sec > 0]
adh = 100*(1-a.out_of_adherence_sec/a.scheduled_sec)
print(" agentes", len(a), "adh min/med/max", round(adh.min(),1), round(adh.median(),1), round(adh.max(),1))
print(" shrinkage componentes % de programado:", {c: round(100*g[c].sum()/t.scheduled_sec, 2) for c in aux + ["absent"]})
# paridad con fact_agent_interval (DAX) para el caso 2
fai = read("fact_agent_interval.csv")
print(" paridad day vs interval:", int(fai.on_call_sec.sum()) == int(t.on_call_sec), int(fai.scheduled_sec.sum()) == int(t.scheduled_sec))
print("tamaño JSON:", (OUT/"report-caso1.json").stat().st_size, (OUT/"report-caso2.json").stat().st_size)

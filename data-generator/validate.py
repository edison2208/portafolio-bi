#!/usr/bin/env python3
"""Validación rápida: calcula KPIs globales y por cola y verifica rangos plausibles."""
import argparse
import sys
from pathlib import Path

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="output", help="Carpeta con los CSV")
a = ap.parse_args()
d = Path(a.data)
fi = pd.read_csv(d / "fact_intervals.csv")
fa = pd.read_csv(d / "fact_agent_interval.csv")
dq = pd.read_csv(d / "dim_queue.csv")


def kpis(f):
    o, ans, ab = f.offered.sum(), f.answered.sum(), f.abandoned.sum()
    return dict(
        offered=int(o), AHT_sec=f.handle_time_sec.sum() / ans,
        SL_pct=100 * f.answered_within_20s.sum() / o,  # SL sobre ofrecidas (convención 80/20)
        ASA_sec=f.answer_wait_total_sec.sum() / ans,
        abandon_pct=100 * ab / o)


def agent_kpis(f):
    busy = f.on_call_sec.sum() + f.acw_sec.sum()
    occ = 100 * busy / (busy + f.available_sec.sum())
    adh = 100 * (1 - f.out_of_adherence_sec.sum() / f.scheduled_sec.sum())
    aux = f[[c for c in f.columns if c.startswith("aux_")]].sum(axis=1).sum()
    shr = 100 * (f.scheduled_sec.sum() - f.logged_in_sec.sum() + aux) / f.scheduled_sec.sum()
    util = 100 * busy / f.logged_in_sec.sum()
    return dict(occupancy_pct=occ, adherence_pct=adh, shrinkage_pct=shr, utilization_pct=util)


tot = {**kpis(fi), **agent_kpis(fa)}
print("=== KPI globales (DATOS SINTÉTICOS) ===")
for k, v in tot.items():
    print(f"{k:>16}: {v:,.1f}")
print("\n=== Por cola ===")
rows = []
for qid, g in fi.groupby("queue_id"):
    r = {"cola": dq.set_index("queue_id").loc[qid, "queue_name"], **kpis(g),
         **agent_kpis(fa[fa.queue_id == qid])}
    rows.append(r)
print(pd.DataFrame(rows).round(1).to_string(index=False))

checks = {
    "SL 70-90%": 70 <= tot["SL_pct"] <= 90,
    "Abandono 3-10%": 3 <= tot["abandon_pct"] <= 10,
    "Ocupación 72-90%": 72 <= tot["occupancy_pct"] <= 90,
    "Adherencia 85-97%": 85 <= tot["adherence_pct"] <= 97,
    "Shrinkage 18-35%": 18 <= tot["shrinkage_pct"] <= 35,
    "answered+abandoned=offered": (fi.answered + fi.abandoned == fi.offered).all(),
    "talk+hold+acw=handle": ((fi.talk_sec + fi.hold_sec + fi.acw_sec) == fi.handle_time_sec).all(),
    "within20s<=answered": (fi.answered_within_20s <= fi.answered).all(),
}
print("\n=== Chequeos ===")
for k, v in checks.items():
    print(("OK   " if v else "FALLA"), k)
sys.exit(0 if all(checks.values()) else 1)

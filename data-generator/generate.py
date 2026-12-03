#!/usr/bin/env python3
"""Generador de datos SINTÉTICOS de contact center (esquema estrella).

Todos los datos son inventados con numpy/pandas y una semilla fija.
No hay datos reales de ninguna empresa. Ver README.md para la lógica.
"""
from __future__ import annotations

import argparse
import math
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

INTERVAL_SEC = 1800
SL_SECONDS = 20
SL_TARGET = 0.80
OCC_SCALE = 0.96  # calibración global de la carga (ocupación planeada)

# --- Parámetros por cola -----------------------------------------------------
# aht: media (seg) de handle time = talk + hold + ACW; cv: coef. de variación;
# peso_agentes: cuota de agentes; target_occ: ocupación objetivo del plan;
# patience: paciencia media de quien llama (seg) antes de abandonar.
QUEUES = {
    "Ventas":    dict(aht=380, cv=0.55, peso=0.27, occ=0.80, patience=150, aht_target=390, aband_target=0.06,
                      shape="doble_pico"),
    "Soporte":   dict(aht=540, cv=0.65, peso=0.40, occ=0.82, patience=210, aht_target=560, aband_target=0.05,
                      shape="mañana"),
    "Cobranza":  dict(aht=300, cv=0.50, peso=0.18, occ=0.78, patience=120, aht_target=310, aband_target=0.08,
                      shape="mediodia"),
    "Retención": dict(aht=450, cv=0.60, peso=0.15, occ=0.74, patience=240, aht_target=470, aband_target=0.04,
                      shape="tarde"),
}

# Turnos (inicio, intervalo de almuerzo relativo, longitud en intervalos de 30 min)
SHIFTS = {
    "A": dict(nombre="Mañana", start=14, length=17, lunch_offset=8),   # 07:00-15:30
    "B": dict(nombre="Intermedio", start=22, length=17, lunch_offset=8),  # 11:00-19:30
    "C": dict(nombre="Tarde", start=25, length=17, lunch_offset=8),    # 12:30-21:00
}
# Horarios de operación (intervalos [ini, fin)) por día de la semana (0=lunes)
OPEN = {0: (14, 42), 1: (14, 42), 2: (14, 42), 3: (14, 42), 4: (14, 42), 5: (16, 28)}  # domingo cerrado

DOW_FACTOR = {0: 1.05, 1: 1.02, 2: 1.00, 3: 0.98, 4: 1.00, 5: 0.92}  # sobre la ocupación objetivo
# Festivos Colombia 2026 (Ley Emiliani). Cerrado como domingo.
HOLIDAYS_2026 = ["2026-01-01", "2026-01-12", "2026-03-23", "2026-04-02", "2026-04-03", "2026-05-01",
                 "2026-05-18", "2026-06-08", "2026-06-15", "2026-06-29", "2026-07-20", "2026-08-07",
                 "2026-08-17", "2026-10-12", "2026-11-02", "2026-11-16", "2026-12-08", "2026-12-25"]

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

NOMBRES = ["Camila", "Santiago", "Valentina", "Mateo", "Sofía", "Samuel", "Daniela", "Juan", "Laura", "Andrés",
           "Natalia", "Felipe", "Paula", "Sebastián", "Carolina", "Julián", "Manuela", "David", "Isabela",
           "Esteban", "Mariana", "Daniel", "Luisa", "Tomás", "Juliana", "Nicolás", "Susana", "Alejandro"]
APELLIDOS = ["Gómez", "Rodríguez", "Martínez", "López", "García", "Hernández", "Ramírez", "Torres", "Vargas",
             "Castaño", "Restrepo", "Zuluaga", "Henao", "Cardona", "Arango", "Ospina", "Mejía", "Londoño",
             "Giraldo", "Álvarez", "Muñoz", "Salazar", "Betancur", "Osorio"]


# --- Utilidades --------------------------------------------------------------
def shape_curve(kind: str) -> np.ndarray:
    """Perfil intradía (48 intervalos) normalizado a media 1 en horario 07-21."""
    x = np.arange(48) / 2.0  # hora decimal
    g = lambda mu, s: np.exp(-0.5 * ((x - mu) / s) ** 2)
    if kind == "doble_pico":
        y = 0.35 + g(10.5, 1.3) + 0.85 * g(15.5, 1.5)
    elif kind == "mañana":
        y = 0.35 + 1.1 * g(10.0, 1.8) + 0.4 * g(15.0, 2.0)
    elif kind == "mediodia":
        y = 0.40 + 1.0 * g(12.5, 1.8) + 0.5 * g(17.0, 1.5)
    else:  # tarde
        y = 0.35 + 0.5 * g(11.0, 1.5) + 1.0 * g(16.0, 1.8)
    m = y[14:42].mean()
    return y / m


def erlang_c(n: float, a: float) -> float:
    """Probabilidad de espera (Erlang C). n puede ser fraccional: se interpola."""
    if n <= 0:
        return 1.0
    lo, hi = math.floor(n), math.ceil(n)

    def ec(k: int) -> float:
        if k <= a or k < 1:
            return 1.0
        s, term = 1.0, 1.0
        for i in range(1, k):
            term *= a / i
            s += term
        term *= a / k
        top = term * k / (k - a)
        return top / (s + top)

    if lo == hi:
        return ec(lo)
    w = n - lo
    return (1 - w) * ec(lo) + w * ec(hi)


# --- Dimensiones -------------------------------------------------------------
def build_dim_date(start: str, end: str) -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
    hol = set(pd.to_datetime(HOLIDAYS_2026))
    d["date_key"] = d["date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["date"].dt.year
    d["month"] = d["date"].dt.month
    d["month_name"] = d["month"].map(lambda m: MESES[m - 1])
    d["week_iso"] = d["date"].dt.isocalendar().week.astype(int)
    d["day_of_week"] = d["date"].dt.dayofweek + 1  # 1=lunes
    d["day_name"] = d["date"].dt.dayofweek.map(lambda i: DIAS[i])
    d["is_weekend"] = (d["date"].dt.dayofweek >= 5).astype(int)
    d["is_holiday"] = d["date"].isin(hol).astype(int)
    d["is_open"] = ((d["date"].dt.dayofweek < 6) & (d["is_holiday"] == 0)).astype(int)
    return d


def build_dim_interval() -> pd.DataFrame:
    return pd.DataFrame({
        "interval_id": range(48),
        "interval_start": [f"{i // 2:02d}:{(i % 2) * 30:02d}" for i in range(48)],
        "hour": [i // 2 for i in range(48)],
        "franja": ["Madrugada" if i < 14 else "Mañana" if i < 24 else "Tarde" if i < 36 else "Noche"
                   for i in range(48)],
    })


def build_dim_queue(queues: list[str]) -> pd.DataFrame:
    rows = []
    for i, q in enumerate(queues, 1):
        p = QUEUES[q]
        rows.append(dict(queue_id=i, queue_name=q, channel="Voz", sla_target_pct=SL_TARGET,
                         sla_threshold_sec=SL_SECONDS, aht_target_sec=p["aht_target"],
                         abandon_target_pct=p["aband_target"]))
    return pd.DataFrame(rows)


def build_dim_shift() -> pd.DataFrame:
    rows = []
    for sid, s in SHIFTS.items():
        a, b = s["start"], s["start"] + s["length"]
        rows.append(dict(shift_id=sid, shift_name=s["nombre"],
                         start_time=f"{a // 2:02d}:{(a % 2) * 30:02d}", end_time=f"{b // 2:02d}:{(b % 2) * 30:02d}",
                         start_interval=a, end_interval=b, lunch_interval=a + s["lunch_offset"],
                         scheduled_hours=s["length"] / 2))
    return pd.DataFrame(rows)


def build_dim_agent(rng, n_agents: int, queues: list[str], start: str) -> pd.DataFrame:
    pesos = np.array([QUEUES[q]["peso"] for q in queues])
    pesos = pesos / pesos.sum()
    qidx = rng.choice(len(queues), size=n_agents, p=pesos)
    # garantizar al menos 3 agentes por cola
    for k in range(len(queues)):
        while (qidx == k).sum() < min(3, n_agents // len(queues)):
            qidx[rng.integers(n_agents)] = k
    shifts = rng.choice(list(SHIFTS), size=n_agents, p=[0.40, 0.30, 0.30])
    names = set()
    rows = []
    t0 = pd.Timestamp(start)
    for i in range(n_agents):
        while True:
            nm = f"{rng.choice(NOMBRES)} {rng.choice(APELLIDOS)}"
            if nm not in names:
                names.add(nm)
                break
        tenure_days = int(rng.integers(30, 365 * 5))
        rows.append(dict(agent_id=f"A{i + 1:03d}", agent_name=nm, queue_id=int(qidx[i]) + 1,
                         shift_id=shifts[i], team=f"Equipo {chr(65 + i % 4)}",
                         hire_date=(t0 - pd.Timedelta(days=tenure_days)).date(),
                         tenure_band="<6 meses" if tenure_days < 180 else "6-12 meses" if tenure_days < 365 else "1+ años",
                         site="Medellín (ficticio)",
                         skill_factor=round(float(np.clip(rng.normal(1.0, 0.10), 0.75, 1.3)), 3)))
    return pd.DataFrame(rows)


# --- Hechos ------------------------------------------------------------------
AUX_COLS = ["aux_break_sec", "aux_lunch_sec", "aux_training_sec", "aux_coaching_sec", "aux_meeting_sec",
            "aux_bathroom_sec", "aux_other_sec"]


def build_agent_intervals(rng, dates: pd.DataFrame, agents: pd.DataFrame) -> pd.DataFrame:
    """Un registro por agente × fecha × intervalo programado (antes de repartir llamadas)."""
    open_dates = dates[dates["is_open"] == 1]
    # patrón de días libres por agente (2 días de lunes-sábado; domingo siempre libre)
    patterns = [(5,), (5,), (5,), (0,), (4,), (2,), (1,), (3,)]
    off_day = {a: patterns[rng.integers(len(patterns))][0] for a in agents["agent_id"]}
    sh = {k: v for k, v in SHIFTS.items()}
    recs = []
    for _, d in open_dates.iterrows():
        dow = int(d["day_of_week"]) - 1
        lo, hi = OPEN[dow]
        for _, a in agents.iterrows():
            if off_day[a["agent_id"]] == dow:
                continue
            # libre adicional rotativo: cada agente descansa 1 sábado de 2
            if dow == 5 and (zlib.crc32(f'{a["agent_id"]}-{int(d["week_iso"])}'.encode()) % 2 == 0):
                continue
            s = sh[a["shift_id"]]
            ini, fin = max(s["start"], lo), min(s["start"] + s["length"], hi)
            if fin <= ini:
                continue
            if dow == 5:  # sábado: turno corto en horario de operación
                ini, fin = lo, hi
            absent = rng.random() < 0.045  # ausentismo no planeado
            late = (not absent) and rng.random() < 0.08
            late_sec = int(rng.integers(300, 1200)) if late else 0
            early_leave = (not absent) and rng.random() < 0.02
            # almuerzo y pausas escalonados por agente (±2 / ±1 intervalos) para no dejar la cola vacía
            lunch_i = s["start"] + s["lunch_offset"] + int(rng.integers(-2, 3)) if dow < 5 else -1
            brk1 = s["start"] + 4 + int(rng.integers(-1, 2))
            brk2 = s["start"] + 13 + int(rng.integers(-1, 2))
            for i in range(ini, fin):
                sched = INTERVAL_SEC
                aux = dict.fromkeys(AUX_COLS, 0)
                logged = sched
                out_adh = 0
                if absent:
                    logged, out_adh = 0, sched
                else:
                    if i == ini and late_sec:
                        logged -= late_sec
                        out_adh += late_sec
                    if early_leave and i == fin - 1:
                        cut = int(rng.integers(600, 1200))
                        logged -= cut
                        out_adh += cut
                    if i == lunch_i:
                        aux["aux_lunch_sec"] = int(min(logged, 1800))
                    if i in (brk1, brk2) and dow < 6:
                        aux["aux_break_sec"] = min(logged, 900)
                    r = rng.random()
                    if r < 0.018:
                        aux["aux_training_sec"] = int(min(logged - sum(aux.values()), 1800 * rng.choice([0.5, 1.0])))
                    elif r < 0.035:
                        aux["aux_coaching_sec"] = int(min(logged - sum(aux.values()), rng.integers(600, 1500)))
                    elif r < 0.050:
                        aux["aux_meeting_sec"] = int(min(logged - sum(aux.values()), rng.integers(600, 1500)))
                    if rng.random() < 0.10:
                        b = int(min(max(logged - sum(aux.values()), 0), rng.integers(120, 300)))
                        aux["aux_bathroom_sec"] += b
                        out_adh += max(0, b - 120)  # tolerancia de 2 min
                    if rng.random() < 0.05:
                        o = int(min(max(logged - sum(aux.values()), 0), rng.integers(180, 600)))
                        aux["aux_other_sec"] = o
                        out_adh += o
                    # capacidad atendible: ya descontando auxiliares
                recs.append((d["date_key"], d["date"], i, a["agent_id"], a["queue_id"], a["shift_id"], sched,
                             logged, out_adh, *[aux[c] for c in AUX_COLS]))
    cols = ["date_key", "date", "interval_id", "agent_id", "queue_id", "shift_id", "scheduled_sec",
            "logged_in_sec", "out_of_adherence_sec", *AUX_COLS]
    df = pd.DataFrame(recs, columns=cols)
    df["capacity_sec"] = (df["logged_in_sec"] - df[AUX_COLS].sum(axis=1)).clip(lower=0)
    df["out_of_adherence_sec"] = df["out_of_adherence_sec"].clip(upper=df["scheduled_sec"])
    return df


def simulate_queues(rng, ai: pd.DataFrame, queues_df: pd.DataFrame, queue_names: list[str]):
    """Genera fact_intervals y devuelve (fact_intervals, tiempo ocupado por cola-intervalo)."""
    ai = ai.copy()
    # Capacidad "planeada" (lo que el WFM conocía): programado menos pausas/almuerzo/capacitación/coaching/reuniones.
    # Ausentismo, llegadas tarde, baños y otros auxiliares NO planeados quedan fuera => generan caídas de SL.
    planned_aux = ["aux_lunch_sec", "aux_break_sec", "aux_training_sec", "aux_coaching_sec", "aux_meeting_sec"]
    ai["plan_cap_sec"] = (ai["scheduled_sec"] - ai[planned_aux].sum(axis=1)).clip(lower=0)
    # un agente ausente no tiene auxiliares registrados: el plan lo contaba con ~80% de capacidad
    ai.loc[ai["logged_in_sec"] == 0, "plan_cap_sec"] = (ai["scheduled_sec"] * 0.80).astype(int)
    grp = ai.groupby(["date_key", "date", "queue_id", "interval_id"])
    plan = grp.agg(plan_cap=("plan_cap_sec", "sum"), cap=("capacity_sec", "sum")).reset_index()
    rows = []
    curves = {q: shape_curve(QUEUES[q]["shape"]) for q in queue_names}
    qid2name = dict(zip(queues_df["queue_id"], queues_df["queue_name"]))
    # factor de volumen diario (ruido + tendencia suave + eventos tipo campaña)
    days = sorted(plan["date_key"].unique())
    day_noise = {(d, q): float(rng.lognormal(0, 0.05)) for d in days for q in queues_df["queue_id"]}
    for r in plan.itertuples(index=False):
        qn = qid2name[r.queue_id]
        p = QUEUES[qn]
        dow = pd.Timestamp(r.date).dayofweek
        # Volumen calibrado a la capacidad: 50% plan WFM + 50% capacidad real (equivale a la reasignación en tiempo real/RTA)
        planned_fte = (0.5 * r.plan_cap * 0.97 + 0.5 * r.cap) / INTERVAL_SEC
        occ = np.clip(OCC_SCALE * p["occ"] * DOW_FACTOR[dow] * (1 + 0.15 * (curves[qn][r.interval_id] - 1)), 0.40, 1.02)
        aht_i = p["aht"] * (1 + 0.04 * (curves[qn][r.interval_id] - 1))
        mu = planned_fte * INTERVAL_SEC / aht_i * occ * day_noise[(r.date_key, r.queue_id)]
        offered = int(rng.poisson(max(mu, 0)))
        n_act = r.cap / INTERVAL_SEC  # agentes-equivalentes realmente disponibles
        if offered == 0:
            rows.append((r.date_key, r.date, r.interval_id, r.queue_id, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
            continue
        # AHT del intervalo: lognormal suma de n llamadas
        sigma2 = math.log(1 + p["cv"] ** 2)
        sigma, mu_ln = math.sqrt(sigma2), math.log(aht_i) - sigma2 / 2
        a_erl = offered * aht_i / INTERVAL_SEC
        n_eff = max(n_act, 0.0)
        if n_eff <= a_erl * 1.02:  # sobrecarga: cola crece, abandono alto
            pw, wq = 1.0, 240.0 * (1 + (a_erl / max(n_eff, 0.3) - 1))
            sl_exp = 0.05
        else:
            pw = erlang_c(n_eff, a_erl)
            wq = aht_i / (n_eff - a_erl)
            sl_exp = 1 - pw * math.exp(-(n_eff - a_erl) * SL_SECONDS / aht_i)
        wq = min(wq, 600.0)
        # abandono: espera exponencial vs paciencia exponencial
        p_ab = pw * (wq / (wq + p["patience"]))
        p_ab = float(np.clip(p_ab * 0.45, 0, 0.60))
        abandoned = int(rng.binomial(offered, p_ab))
        answered = offered - abandoned
        sl_exp = float(np.clip(sl_exp, 0, 1))
        within = int(rng.binomial(answered, sl_exp)) if answered else 0
        if answered:
            tot = float(np.clip(rng.normal(answered * aht_i, math.sqrt(answered) * aht_i * p["cv"] * 0.9),
                                answered * aht_i * 0.5, answered * aht_i * 1.7))
            talk = tot * float(np.clip(rng.normal(0.77, 0.015), 0.7, 0.85))
            hold = tot * float(np.clip(rng.normal(0.07, 0.01), 0.03, 0.12))
            acw = tot - talk - hold
            asa_total = float(np.clip(rng.normal(answered * pw * wq * 0.6, answered * 3 + 1), 0, None))
            asa_total = max(asa_total, answered * 1.5)
        else:
            tot = talk = hold = acw = asa_total = 0.0
        ab_wait_total = abandoned * float(np.clip(rng.normal(p["patience"] * 0.55, 15), 8, 600))
        longest = int(min(1800, max(5, rng.gamma(2.0, wq / 2 if wq > 0 else 10))))
        rows.append((r.date_key, r.date, r.interval_id, r.queue_id, offered, answered, abandoned, within,
                     round(tot), round(talk), round(hold), round(acw), round(asa_total), round(ab_wait_total),
                     longest))
    cols = ["date_key", "date", "interval_id", "queue_id", "offered", "answered", "abandoned",
            "answered_within_20s", "handle_time_sec", "talk_sec", "hold_sec", "acw_sec",
            "answer_wait_total_sec", "abandon_wait_total_sec", "longest_wait_sec"]
    fi = pd.DataFrame(rows, columns=cols)
    fi["acw_sec"] = fi["handle_time_sec"] - fi["talk_sec"] - fi["hold_sec"]  # consistencia exacta
    return fi


def distribute_to_agents(rng, ai: pd.DataFrame, fi: pd.DataFrame) -> pd.DataFrame:
    """Reparte talk/hold/ACW de la cola entre los agentes disponibles de ese intervalo."""
    ai = ai.merge(fi[["date_key", "queue_id", "interval_id", "talk_sec", "hold_sec", "acw_sec", "answered"]],
                  on=["date_key", "queue_id", "interval_id"], how="left")
    ai[["talk_sec", "hold_sec", "acw_sec", "answered"]] = ai[["talk_sec", "hold_sec", "acw_sec", "answered"]].fillna(0)
    ai["w"] = ai["capacity_sec"] * rng.uniform(0.7, 1.3, len(ai))
    key = ["date_key", "queue_id", "interval_id"]
    ai["w_sum"] = ai.groupby(key)["w"].transform("sum")
    share = (ai["w"] / ai["w_sum"].replace(0, 1)).where(ai["w_sum"] > 0, 0.0)
    busy_q = ai["talk_sec"] + ai["hold_sec"] + ai["acw_sec"]
    cap_q = ai.groupby(key)["capacity_sec"].transform("sum")
    ratio = ((cap_q * 0.985) / busy_q.replace(0, 1)).clip(upper=1.0).where(busy_q > 0, 1.0)
    for c in ["talk_sec", "hold_sec", "acw_sec"]:
        ai[c + "_ag"] = (ai[c] * share * ratio).round()
        ai[c + "_ag"] = np.minimum(ai[c + "_ag"], ai["capacity_sec"])
    ai["calls_handled"] = (ai["answered"] * share * ratio).round().astype(int)
    out = ai.drop(columns=["talk_sec", "hold_sec", "acw_sec", "answered", "w", "w_sum"])
    out = out.rename(columns={"talk_sec_ag": "talk_sec", "hold_sec_ag": "hold_sec", "acw_sec_ag": "acw_sec"})
    out["on_call_sec"] = out["talk_sec"] + out["hold_sec"]
    busy = out["on_call_sec"] + out["acw_sec"]
    over = (busy > out["capacity_sec"])
    out.loc[over, "acw_sec"] = (out["capacity_sec"] - out["on_call_sec"]).clip(lower=0)[over]
    out["available_sec"] = (out["capacity_sec"] - out["on_call_sec"] - out["acw_sec"]).clip(lower=0)
    out = out.drop(columns=["capacity_sec"])
    return out


def main():
    ap = argparse.ArgumentParser(description="Generador de datos sintéticos de contact center (esquema estrella)")
    ap.add_argument("--start", default="2026-01-01", help="Fecha inicial YYYY-MM-DD")
    ap.add_argument("--end", default="2026-03-31", help="Fecha final YYYY-MM-DD")
    ap.add_argument("--queues", default="Ventas,Soporte,Cobranza,Retención",
                    help=f"Colas separadas por coma. Disponibles: {', '.join(QUEUES)}")
    ap.add_argument("--agents", type=int, default=240, help="Número de agentes")
    ap.add_argument("--seed", type=int, default=42, help="Semilla (reproducible)")
    ap.add_argument("--out", default="output", help="Carpeta de salida de los CSV")
    args = ap.parse_args()

    qn = [q.strip() for q in args.queues.split(",") if q.strip()]
    bad = [q for q in qn if q not in QUEUES]
    if bad:
        ap.error(f"Cola desconocida: {bad}. Disponibles: {list(QUEUES)}")
    rng = np.random.default_rng(args.seed)

    dim_date = build_dim_date(args.start, args.end)
    dim_queue = build_dim_queue(qn)
    dim_shift = build_dim_shift()
    dim_agent = build_dim_agent(rng, args.agents, qn, args.start)
    dim_interval = build_dim_interval()

    ai = build_agent_intervals(rng, dim_date, dim_agent)
    fi = simulate_queues(rng, ai, dim_queue, qn)
    fai = distribute_to_agents(rng, ai, fi)

    fai = fai.drop(columns=["planned_cap"], errors="ignore")
    fai_cols = ["date_key", "interval_id", "agent_id", "queue_id", "shift_id", "scheduled_sec", "logged_in_sec",
                "available_sec", "on_call_sec", "talk_sec", "hold_sec", "acw_sec", *AUX_COLS,
                "out_of_adherence_sec", "calls_handled"]
    fai = fai[fai_cols]
    fi_out = fi.copy()
    fi_out["date"] = pd.to_datetime(fi_out["date"]).dt.date
    fi_out = fi_out[["date_key", "date"] + [c for c in fi_out.columns if c not in ("date_key", "date")]]
    kd = dim_date.set_index("date_key")["date"].dt.date
    fai.insert(1, "date", fai["date_key"].map(kd))

    # Agregado diario por agente (conveniente para Power BI)
    num = [c for c in fai_cols if c.endswith("_sec") or c == "calls_handled"]
    fai_cols = list(fai.columns)
    fai[num] = fai[num].round().astype(int)
    fad = fai.groupby(["date_key", "date", "agent_id", "queue_id", "shift_id"], as_index=False)[num].sum()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dim_date.assign(date=dim_date["date"].dt.date).to_csv(out / "dim_date.csv", index=False)
    dim_interval.to_csv(out / "dim_interval.csv", index=False)
    dim_queue.to_csv(out / "dim_queue.csv", index=False)
    dim_agent.to_csv(out / "dim_agent.csv", index=False)
    dim_shift.to_csv(out / "dim_shift.csv", index=False)
    fi_out.to_csv(out / "fact_intervals.csv", index=False)
    fai.to_csv(out / "fact_agent_interval.csv", index=False)
    fad.to_csv(out / "fact_agent_day.csv", index=False)
    print(f"OK -> {out.resolve()}  (fact_intervals={len(fi_out):,}, fact_agent_interval={len(fai):,}, "
          f"fact_agent_day={len(fad):,}, agentes={len(dim_agent)}, colas={len(dim_queue)})")
    print("Datos sintéticos: generados con semilla", args.seed)


if __name__ == "__main__":
    main()

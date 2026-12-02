"""
analyze_slab.py — analysis behind the Slab Pulse Simulator report.

Three analyses, in order of importance to the user.

  1. CYCLE-BY-CYCLE RESPONSE (primary)
     Peak-load deflection for every LVDT, cycle by cycle, both conditions.
     Reports growth in deflection magnitude from the first to the last
     cycle and the typical step between consecutive cycles. Growth is
     measured on |deflection| so that a channel reading negative and a
     channel reading positive both count as growing when they move
     further from zero. This compares like with like: same sensor,
     same position, same load, different cycle. It makes no assumption about
     what the slab does between sensors.

  2. SATURATION RATIO (secondary)
     Saturated peak deflection divided by OMC peak deflection, per sensor,
     with a bootstrap interval on the joint sensors.

  3. SURFACE SCOPE CHECK (supporting)
     Leave-one-sensor-out test of the polynomial surface the viewer draws
     between the LVDTs. Establishes where the viewer stops being quantitative.

Signs are used exactly as recorded. Nothing here treats a sign difference
between sensors as an error.

Usage
    python analyze_slab.py OMC_first5cycles_load_LVDT.txt \
                           Saturated_first5cycles_load_LVDT_C1C3_reversed.txt \
                           --out results
"""

import argparse
import os
import numpy as np
import pandas as pd

# sensor positions in inches from the joint centre, copied from index.html
POS = {
    "A1": (47, 47), "A2": (47, 0), "A3": (47, -47),
    "RB1": (1.25, 47), "RB2": (0.5, 0), "RB3": (1.25, -47),
    "LB1": (-1.25, 47), "LB2": (-1.25, 0), "LB3": (-1.25, -47),
    "C1": (-47, 47), "C2": (-47, 0), "C3": (-47, -47),
}
RIGHT = ["A1", "A2", "A3", "RB1", "RB2", "RB3"]
LEFT = ["C1", "C2", "C3", "LB1", "LB2", "LB3"]
JOINT = ["RB2", "LB2"]          # the two sensors at the loaded joint
NOISE_FLOOR_MILS = 0.3          # channels moving less than this are reported separately

COLS = {
    "A1": "DCDT_Right_Slab_A1", "A2": "DCDT_Right_Slab_A2", "A3": "DCDT_Right_Slab_A3",
    "RB1": "DCDT_Right_Slab_B1", "RB2": "DCDT_Right_Slab_B2_derived", "RB3": "DCDT_Right_Slab_B3",
    "LB1": "DCDT_Left_Slab_B1", "LB2": "DCDT_Left_Slab_B2_Bot", "LB3": "DCDT_Left_Slab_B3",
    "C1": "DCDT_Left_Slab_C1", "C2": "DCDT_Left_Slab_C2", "C3": "DCDT_Left_Slab_C3",
}

B5 = lambda x, z: np.array([1.0, x, z, x * z, z * z])
B6 = lambda x, z: np.array([1.0, x, z, x * z, z * z, x * z * z])


def load(path):
    df = pd.read_csv(path, sep="\t")
    df = df.rename(columns={v: k for k, v in COLS.items()})
    missing = [c for c in ["cycle", "Load_kip"] + list(POS) if c not in df.columns]
    if missing:
        raise SystemExit(f"{path}: missing columns {missing}")
    return df


def peak_rows(df):
    """One row per cycle, taken at that cycle's maximum load."""
    return df.loc[df.groupby("cycle")["Load_kip"].idxmax()].set_index("cycle")


# ---------------------------------------------------------------- analysis 1
def cycle_table(df, condition):
    pk = peak_rows(df)
    rows = []
    for s in POS:
        v = pk[s].to_numpy(float) * 1000.0            # mils
        amp = float(np.median(np.abs(v)))
        rows.append({
            "condition": condition,
            "sensor": s,
            **{f"cycle_{c}_mils": float(x) for c, x in zip(pk.index, v)},
            "median_abs_mils": amp,
            "drift_pct": 100.0 * (abs(v[-1]) - abs(v[0])) / abs(v[0]) if abs(v[0]) > 1e-9 else np.nan,
            "step_pct": 100.0 * float(np.median(np.abs(np.diff(v)))) / amp if amp > 1e-9 else np.nan,
            "below_noise_floor": amp < NOISE_FLOOR_MILS,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- analysis 2
def ratio_table(frames):
    pk = {c: peak_rows(d) for c, d in frames.items()}
    rows = []
    for s in POS:
        a = float(np.median(np.abs(pk["OMC"][s]))) * 1000
        b = float(np.median(np.abs(pk["Saturated"][s]))) * 1000
        rows.append({"sensor": s, "OMC_mils": a, "Saturated_mils": b,
                     "ratio": b / a if a > 1e-9 else np.nan,
                     "below_noise_floor": min(a, b) < NOISE_FLOOR_MILS})
    return pd.DataFrame(rows)


def ratio_ci(frames, sensor, n=4000, seed=451):
    rng = np.random.default_rng(seed)
    a = np.abs(peak_rows(frames["OMC"])[sensor].to_numpy(float))
    b = np.abs(peak_rows(frames["Saturated"])[sensor].to_numpy(float))
    r = [np.median(rng.choice(b, len(b))) / np.median(rng.choice(a, len(a))) for _ in range(n)]
    return float(np.median(b) / np.median(a)), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


# ---------------------------------------------------------------- analysis 3
def surface_check(df, condition):
    """Hold out one LVDT, refit the surface from the rest, predict at the held-out spot."""
    pk = peak_rows(df)
    rows = []
    for cyc, r in pk.iterrows():
        for panel, sensors in (("right", RIGHT), ("left", LEFT)):
            vals = [r[s] for s in sensors]
            spread = (max(vals) - min(vals)) * 1000
            for held in sensors:
                kept = [s for s in sensors if s != held]
                A = np.array([B5(*POS[s]) for s in kept])
                b = np.array([r[s] for s in kept])
                pred = float(B5(*POS[held]) @ np.linalg.solve(A, b))
                meas = float(r[held])
                rows.append({
                    "condition": condition, "panel": panel, "cycle": int(cyc), "sensor": held,
                    "measured_mils": meas * 1000, "predicted_mils": pred * 1000,
                    "abs_error_mils": abs(pred - meas) * 1000,
                    "panel_spread_mils": spread,
                    "error_over_spread": abs(pred - meas) * 1000 / spread if spread > 1e-9 else np.nan,
                })
    return pd.DataFrame(rows)


def fit_condition_number(df):
    r = peak_rows(df).iloc[0]
    A = np.array([B6(*POS[s]) for s in RIGHT])
    b = np.array([r[s] for s in RIGHT])
    coef = np.linalg.solve(A, b)
    return float(np.linalg.cond(A)), float(np.abs(A @ coef - b).max())


# ---------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs=2, help="OMC file then saturated file")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    frames = {}
    for p in args.files:
        label = "OMC" if "OMC" in os.path.basename(p).upper() else "Saturated"
        frames[label] = load(p)
        d = frames[label]
        print(f"{label:10s} {len(d)} rows, {d.cycle.nunique()} cycles, "
              f"peak load {peak_rows(d).Load_kip.mean():.2f} kip")

    # --- 1 cycle by cycle ---
    cyc = pd.concat([cycle_table(d, c) for c, d in frames.items()], ignore_index=True)
    cyc.to_csv(f"{args.out}/cycle_by_cycle.csv", index=False)

    print("\n" + "=" * 92)
    print("1  CYCLE-BY-CYCLE PEAK DEFLECTION  (mils = 0.001 in, sign as recorded)")
    print("=" * 92)
    cyccols = [c for c in cyc.columns if c.startswith("cycle_")]
    for cond in ("OMC", "Saturated"):
        g = cyc[cyc.condition == cond]
        print(f"\n{cond}")
        show = g[["sensor"] + cyccols + ["drift_pct", "step_pct"]].copy()
        print(show.round(3).to_string(index=False))
        ok = g[~g.below_noise_floor]
        print(f"  median growth in deflection magnitude, cycle 1 to last : "
              f"{ok.drift_pct.median():+6.1f} %   "
              f"(excluding {int(g.below_noise_floor.sum())} channel(s) below "
              f"{NOISE_FLOOR_MILS} mils)")
        print(f"  median step between cycles   : {ok.step_pct.median():6.1f} %")
        n_grow = int((ok.drift_pct > 0).sum())
        print(f"  channels growing in magnitude: {n_grow} of {len(ok)}")

    # --- 2 saturation ratio ---
    rt = ratio_table(frames)
    rt.to_csv(f"{args.out}/saturation_ratio.csv", index=False)
    print("\n" + "=" * 92)
    print("2  SATURATED / OMC PEAK DEFLECTION")
    print("=" * 92)
    print(rt.round(3).to_string(index=False))
    for s in JOINT:
        m, lo, hi = ratio_ci(frames, s)
        print(f"  {s}: ratio {m:.2f}, bootstrap 95% CI [{lo:.2f}, {hi:.2f}]")

    # --- 3 surface scope check ---
    sc = pd.concat([surface_check(d, c) for c, d in frames.items()], ignore_index=True)
    sc.to_csv(f"{args.out}/surface_check.csv", index=False)
    print("\n" + "=" * 92)
    print("3  SURFACE SCOPE CHECK  (leave one LVDT out, predict it from the rest)")
    print("=" * 92)
    for cond, g in sc.groupby("condition"):
        print(f"  {cond:10s} median error {g.abs_error_mils.median():7.2f} mils   "
              f"panel shape {g.panel_spread_mils.median():7.2f} mils   "
              f"error/shape {g.error_over_spread.median():.2f}")
    cn, rep = fit_condition_number(frames["OMC"])
    print(f"  full 6-term fit: condition number {cn:.2e}, reproduces sensors to {rep:.1e} in")
    worst = sc.loc[sc.error_over_spread.idxmax()]
    print(f"  worst case: {worst.condition} cycle {int(worst.cycle)} hold {worst.sensor} -> "
          f"measured {worst.measured_mils:.3f}, predicted {worst.predicted_mils:.3f} mils")

    print(f"\nWrote cycle_by_cycle.csv, saturation_ratio.csv, surface_check.csv to {args.out}/")


if __name__ == "__main__":
    main()

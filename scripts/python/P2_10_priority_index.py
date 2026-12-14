#!/usr/bin/env python3
"""
P2-5.2  Municipality (palika) priority index and sensitivity analysis
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

Five components per palika (all: higher value = higher priority), from palika_indicators.csv
  C1 access deficit        % of residents > 120 min walk from the nearest service site
  C2 hospital access       median minutes (walking + vehicle) to a district/referral hospital
  C3 vulnerable people     women 15-49 plus children under 5 who live > 120 min from a service site (count)
  C4 facility fragility    expected extra walking minutes per resident if 13 random facilities fail
  C5 road dependence       mean extra person-hours per 1,000 residents when a heavily used road link closes

Baseline score: min-max scaling of each component to 0-100, weights 25 / 25 / 20 / 15 / 15
(analyst choice, stated openly). Robustness: equal weights; percentile-rank scaling; access-only;
each component dropped in turn; MAP-based walking surface in C1; and 10,000 random weight sets
(Dirichlet(1,1,1,1,1), seed 42).

Usage: python P2_10_priority_index.py <data/processed> <out dir>
"""
import sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr, rankdata

PROC = sys.argv[1] if len(sys.argv) > 1 else "data/processed"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
COMP = ["C1_access_deficit", "C2_hospital_access", "C3_vulnerable_people", "C4_facility_fragility", "C5_road_dependence"]
BASE_W = np.array([25, 25, 20, 15, 15]) / 100.0


def minmax(x):
    x = np.asarray(x, float); return (x - x.min()) / (x.max() - x.min()) * 100


def pct_rank(x):
    return (rankdata(x) - 1) / (len(x) - 1) * 100


def ranks(score):        # 1 = highest priority
    return rankdata(-score, method="min").astype(int)


def main():
    d = pd.read_csv(f"{PROC}/palika_indicators.csv")
    raw = pd.DataFrame({COMP[0]: d.fac_pct_beyond_120, COMP[1]: d.hosp_median_min, COMP[2]: d.vuln_n_beyond_120,
                        COMP[3]: d.loss13_extra_min, COMP[4]: d.road_ph_per_1000})
    S = np.column_stack([minmax(raw[c]) for c in COMP])
    base = S @ BASE_W; rk = ranks(base)
    out = d[["adm3_pcode", "palika", "district", "pop_total"]].copy()
    for c, s in zip(COMP, S.T): out[c + "_score"] = s.round(1)
    out["priority_score"] = base.round(1); out["rank"] = rk

    # ---------- sensitivity variants
    var = {}
    var["equal weights"] = S @ (np.ones(5) / 5)
    Sp = np.column_stack([pct_rank(raw[c]) for c in COMP]); var["percentile-rank scaling"] = Sp @ BASE_W
    var["access only (C1+C2)"] = S[:, :2].mean(axis=1)
    for i, c in enumerate(COMP):
        w = BASE_W.copy(); w[i] = 0; var[f"without {c}"] = S @ (w / w.sum())
    raw_map = raw.copy(); raw_map[COMP[0]] = d.fac_pct_beyond_120_map
    Sm = np.column_stack([minmax(raw_map[c]) for c in COMP]); var["MAP walking surface in C1"] = Sm @ BASE_W
    rows = []
    top5 = set(np.argsort(-base)[:5])
    for k, v in var.items():
        r = ranks(v); t5 = set(np.argsort(-v)[:5])
        rows.append(dict(variant=k, spearman_vs_baseline=round(spearmanr(base, v)[0], 3), top5_overlap=len(top5 & t5),
                         top5=", ".join(d.palika[np.argsort(-v)[:5]])))

    rng = np.random.default_rng(42); W = rng.dirichlet(np.ones(5), 10000)
    R = np.array([ranks(S @ w) for w in W])                    # 10000 x 23
    out["rank_median_random_w"] = np.median(R, axis=0).astype(int)
    out["rank_p5"] = np.percentile(R, 5, axis=0).astype(int); out["rank_p95"] = np.percentile(R, 95, axis=0).astype(int)
    out["pct_draws_top5"] = ((R <= 5).mean(axis=0) * 100).round(0)
    # tiers follow the natural break in the baseline score (62.5 at rank 6 -> 43.5 at rank 7)
    out["tier"] = np.where(out.rank_median_random_w <= 6, "1 - highest priority",
                  np.where(out.rank_median_random_w <= 12, "2 - high", "3 - moderate"))
    out = out.sort_values("rank"); out.to_csv(f"{OUT}/priority_index_by_palika.csv", index=False)
    sens = pd.DataFrame(rows); sens.to_csv(f"{OUT}/priority_index_sensitivity.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(out[["rank", "palika", "district", "pop_total", "priority_score", "rank_median_random_w", "rank_p5", "rank_p95",
               "pct_draws_top5", "tier"]].to_string(index=False))
    print("\nSensitivity of the baseline ranking:"); print(sens.to_string(index=False))
    print("\nComponent correlations (Spearman):"); print(raw.corr(method="spearman").round(2).to_string())


if __name__ == "__main__":
    main()

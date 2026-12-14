#!/usr/bin/env python3
"""
P2-6.1  Outside check of the priority index against WHO's medical camp kit (MCK) sites
Project 2: Health access after the Jajarkot earthquake (Karnali, Nepal)

WHO set up three temporary health facilities with medical camp kits, handed over in Barekot Rural
Municipality and Nalgad Municipality (Jajarkot) and Aathbiskot Municipality (Rukum West)
(WHO Nepal, 16 April 2024). Public sources give the municipality, not coordinates, so the check
is at palika level.

Question: if three of the 23 palikas were drawn at random, how often would they rank as high on my
index as these three? (Exact test over all 1,771 possible triples.) The index uses no information
about where MCKs were placed, but WHO's choice also reflected earthquake damage, which the index
does not include, so agreement shows consistency with the response, not that the index predicts it.

Usage: python P2_11_mck_validation.py <data/processed> <out dir>
"""
import sys, itertools
import numpy as np, pandas as pd

PROC = sys.argv[1] if len(sys.argv) > 1 else "data/processed"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
MCK = ["Barekot", "Nalgad", "Aathabisakot"]        # WHO spelling: Aathbiskot


def main():
    d = pd.read_csv(f"{PROC}/priority_index_by_palika.csv")
    ind = pd.read_csv(f"{PROC}/palika_indicators.csv")
    m = d.merge(ind[["adm3_pcode", "fac_n_beyond_120", "fac_pct_beyond_120", "hosp_median_min"]], on="adm3_pcode")
    sel = m[m.palika.isin(MCK)].copy()
    ranks = sel["rank"].values
    n = len(m); k = len(MCK)
    obs_mean = ranks.mean()
    allr = m["rank"].values
    means = np.array([np.mean(c) for c in itertools.combinations(allr, k)])
    p_mean = float((means <= obs_mean).mean())
    top = int((m["rank"] <= 6).sum())
    p_top6 = float(np.mean([all(r <= 6 for r in c) for c in itertools.combinations(allr, k)]))
    print(sel[["palika", "district", "rank", "priority_score", "rank_median_random_w", "rank_p5", "rank_p95",
               "tier", "fac_pct_beyond_120", "hosp_median_min"]].to_string(index=False))
    print(f"\nobserved ranks {sorted(ranks.tolist())} (mean {obs_mean:.1f}); mean rank expected by chance {np.mean(allr):.1f}")
    print(f"P(three random palikas have a mean rank this good or better) = {p_mean:.4f}")
    print(f"P(three random palikas are all in the top 6) = {p_top6:.4f} ({int(round(p_top6*len(means)))} of {len(means)} triples)")
    res = sel[["palika", "district", "rank", "priority_score", "rank_p5", "rank_p95", "pct_draws_top5", "tier",
               "fac_pct_beyond_120", "hosp_median_min"]].copy()
    res["exact_test_p_mean_rank"] = round(p_mean, 4); res["exact_test_p_all_top6"] = round(p_top6, 4)
    res.to_csv(f"{OUT}/validation_mck_palikas.csv", index=False)


if __name__ == "__main__":
    main()

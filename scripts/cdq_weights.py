"""Derive CDQ metric weights from the corpus results and test how much they matter.

Input: benchmarks/metric_results/ms_results_review.csv (rows marked for correlation)
and the per-system score files in benchmarks/metric_results/claude_code/.
Outputs: CSV files in benchmarks/cdq_weights/.
"""

import json

import numpy as np
import pandas as pd

from fyp_cdq.config import BENCHMARKS_DIR, PROJECT_ROOT
from fyp_cdq.extractors.agent_loader import extraction_to_published_ops, load_agent_extraction

METRICS = ["SM", "IFN", "ICP", "NED", "CHD", "CHM"]
COLUMNS = {"sm": "SM", "ifn": "IFN", "icp-": "ICP", "ned": "NED", "chd": "CHD", "chm": "CHM"}
ADDED = ["MS002", "MS003", *[f"MS{i}" for i in range(113, 123)]]
SEED = 42
RESAMPLES = 5000
RESULTS_DIR = BENCHMARKS_DIR / "metric_results"
OUT_DIR = BENCHMARKS_DIR / "cdq_weights"


def utilities(raw):
    """Map raw metric values to [0, 1], where 1 is best."""
    return pd.DataFrame({
        "SM": (raw.SM + 1) / 2,
        "IFN": 1 / (1 + np.log1p(raw.IFN)),
        "ICP": 1 - raw.ICP,
        "NED": 1 - raw.NED,
        "CHD": raw.CHD,
        "CHM": raw.CHM,
    }).clip(0, 1)


def minmax(x):
    return (x - x.min()) / (x.max() - x.min())


def equal(x):
    return pd.Series(1 / x.shape[1], index=x.columns)


def std_dev(x):
    s = x.std()
    return s / s.sum()


def entropy(x):
    p = x / x.sum()
    e = -(p * np.log(p.where(p > 0))).sum() / np.log(len(x))
    return (1 - e) / (1 - e).sum()


def critic(x, method="pearson"):
    """Contrast (std) times conflict (sum of 1 - correlation with the others)."""
    c = x.std() * (1 - x.corr(method=method)).sum()
    return c / c.sum()


def critic_minmax(x):
    """CRITIC after per-column min-max scaling, as in the original method."""
    return critic(minmax(x))


def critic_spearman(x):
    # Pearson on ranks equals Spearman and needs no SciPy.
    scaled = minmax(x)
    c = scaled.std() * (1 - scaled.rank().corr()).sum()
    return c / c.sum()


SCHEMES = {"equal": equal, "std_dev": std_dev, "entropy": entropy,
           "critic": critic, "critic_minmax": critic_minmax}


def score_file(system, metric):
    path = RESULTS_DIR / "claude_code" / system / f"{metric}_score.json"
    return json.loads(path.read_text(encoding="utf-8"))


def without_default_cohesion(raw):
    """Recompute CHD and CHM without services scored 1.0 for having < 2 interfaces.

    A thin service is identified by 1.0 in both metrics and fewer than two operations.
    Operation counts per service come from the extraction file.
    """
    raw = raw.copy()
    thin = total = 0
    for system, row in raw.iterrows():
        extraction = load_agent_extraction(PROJECT_ROOT / row.extraction)
        per_service = {m: score_file(system, m.lower())["microservice_scores"]
                       for m in ("CHD", "CHM")}
        ops = extraction_to_published_ops(extraction, set(per_service["CHD"]))
        total += len(per_service["CHD"])
        thin += sum(len(ops[s]) < 2 for s in per_service["CHD"])
        for metric, scores in per_service.items():
            kept = [v for s, v in scores.items() if len(ops[s]) >= 2]
            raw.loc[system, metric] = np.mean(kept) if kept else np.nan
    print(f"\nservices with a default cohesion score: {thin} of {total}")
    return raw


def with_ned_bounds(raw, lo, hi):
    raw = raw.copy()
    for system in raw.index:
        sizes = score_file(system, "ned")["metadata"]["service_sizes"].values()
        raw.loc[system, "NED"] = np.mean([not lo <= n <= hi for n in sizes])
    return raw


def cdq(u, w):
    return u.mul(w[u.columns], axis=1).sum(axis=1)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    review = pd.read_csv(RESULTS_DIR / "ms_results_review.csv").set_index("system_id")
    raw = review[review.include_in_correlation == "yes"].rename(columns=COLUMNS)
    u = utilities(raw)
    assert not u.isna().any().any(), "included rows must have all six metrics"
    print(f"systems: {len(u)}")

    # Check the review file against the metric run it was built from.
    summary = pd.read_csv(RESULTS_DIR / "claude_code" / "summary.csv").set_index("system_id")
    summary = summary.rename(columns=COLUMNS).loc[raw.index, METRICS]
    print("largest difference from summary.csv:", (summary - raw[METRICS]).abs().max().max())

    weights = pd.DataFrame({name: f(u) for name, f in SCHEMES.items()})
    weights.to_csv(OUT_DIR / "weights_by_scheme.csv", float_format="%.4f")
    print("\nweights:\n", weights.round(3))

    final = weights["critic_minmax"]
    boot = pd.DataFrame([
        critic_minmax(u.iloc[rng.integers(0, len(u), len(u))]) for _ in range(RESAMPLES)
    ]).quantile([0.025, 0.975]).T
    loo = pd.DataFrame([critic_minmax(u.drop(s)) for s in u.index], index=u.index)
    recommended = pd.DataFrame({
        "weight": final, "boot_low": boot[0.025], "boot_high": boot[0.975],
        "loo_min": loo.min(), "loo_max": loo.max()})
    recommended.to_csv(OUT_DIR / "weights_recommended.csv", float_format="%.4f")
    print("\nrecommended:\n", recommended.round(4))

    # Which parts of CRITIC drive each weight, and how far each metric moves CDQ.
    scaled = minmax(u)
    parts = pd.DataFrame({
        "raw_mean": raw[METRICS].mean(), "utility_mean": u.mean(), "utility_std": u.std(),
        "scaled_std": scaled.std(), "conflict": (1 - scaled.corr()).sum(),
        "weight": final, "share_of_spread": final * u.std() / (final * u.std()).sum()})
    parts.to_csv(OUT_DIR / "metric_diagnostics.csv", float_format="%.4f")
    print("\ndiagnostics:\n", parts.round(3))
    u.corr().to_csv(OUT_DIR / "correlation.csv", float_format="%.4f")
    print("\nPearson:\n", u.corr().round(2), "\nSpearman:\n", u.rank().corr().round(2))

    thin_free = without_default_cohesion(raw)
    variants = {
        "main": u,
        "no_default_cohesion": utilities(thin_free).dropna(),
        "with_calls_only": u[raw.calls > 0],
        "without_added_systems": u.drop(ADDED, errors="ignore"),
        "without_MS115": u.drop("MS115"),
        "ned_bounds_5_20": utilities(with_ned_bounds(raw, 5, 20)),
        "ned_bounds_4_42": utilities(with_ned_bounds(raw, 4, 42)),
        "all_scored_systems": utilities(
            review.rename(columns=COLUMNS)[METRICS]).dropna(),
    }
    sensitivity = pd.DataFrame({k: critic_minmax(v) for k, v in variants.items()})
    sensitivity["spearman_correlation"] = critic_spearman(u)
    sensitivity.to_csv(OUT_DIR / "sensitivity.csv", float_format="%.4f")
    print("\nsensitivity:\n", sensitivity.T.round(3))
    print({k: len(v) for k, v in variants.items()})

    scores = pd.DataFrame({"name": raw.name})
    for s in SCHEMES:
        scores[f"cdq_{s}"] = cdq(u, weights[s])
    scores.sort_values("cdq_critic_minmax", ascending=False).to_csv(
        OUT_DIR / "scores.csv", float_format="%.4f")
    ranks = scores.drop(columns="name").rank(ascending=False)
    top = {s: set(scores[f"cdq_{s}"].nlargest(10).index) for s in SCHEMES}
    agreement = pd.DataFrame({
        "spearman_vs_equal": [ranks[f"cdq_{s}"].corr(ranks.cdq_equal) for s in SCHEMES],
        "top10_shared_with_equal": [len(top[s] & top["equal"]) for s in SCHEMES],
        "largest_rank_shift": [(ranks[f"cdq_{s}"] - ranks.cdq_equal).abs().max()
                               for s in SCHEMES],
    }, index=list(SCHEMES))
    agreement.to_csv(OUT_DIR / "ranking_agreement.csv", float_format="%.4f")
    print("\nagreement:\n", agreement.round(3))
    print("\ncdq:\n", scores.cdq_critic_minmax.describe().round(3))
    print(scores.sort_values("cdq_critic_minmax", ascending=False)
          [["name", "cdq_equal", "cdq_critic_minmax"]].iloc[np.r_[0:10, -5:0]].round(3))


if __name__ == "__main__":
    main()

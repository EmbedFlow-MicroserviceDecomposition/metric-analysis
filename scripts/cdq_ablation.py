"""Refit CDQ weights for every subset with three to five metrics."""

from itertools import combinations

import pandas as pd

from scripts.cdq_weights import COLUMNS, RESULTS_DIR, cdq, critic_minmax, utilities

OUTPUT_DIR = RESULTS_DIR.parent / "cdq_ablation"


def evaluate_subset(utility, baseline, removed):
    retained = [metric for metric in utility.columns if metric not in removed]
    subset = utility[retained]
    weights = critic_minmax(subset)
    scores = cdq(subset, weights)
    error = scores - baseline
    absolute_error = error.abs()
    result = {
        "retained_count": len(retained),
        "removed_metrics": ", ".join(removed),
        "retained_metrics": ", ".join(retained),
        **{f"weight_{metric}": weights.get(metric, 0.0) for metric in utility.columns},
        "mean_cdq_minus": scores.mean(),
        "mae": absolute_error.mean(),
        "rmse": (error.pow(2).mean()) ** 0.5,
        "mean_error": error.mean(),
        "max_absolute_error": absolute_error.max(),
        "spearman": scores.rank().corr(baseline.rank()),
    }
    details = pd.DataFrame({
        "removed_metrics": result["removed_metrics"],
        "retained_count": len(retained),
        "full_cdq": baseline,
        "subset_cdq": scores,
        "error": error,
        "absolute_error": absolute_error,
    })
    return result, details


def write_report(summary, baseline_weights, baseline):
    lines = [
        "# CDQ ablation study",
        "",
        f"Full CDQ uses the six metrics for the {len(baseline)} systems marked `yes` in "
        "[ms_results_review.csv](../metric_results/ms_results_review.csv). "
        "For each of the 41 subsets, refit CRITIC weights using min-max scaled utilities "
        "for the retained metrics on the same cohort. Score each system with the original "
        "utility functions and the refitted weights. Removed metrics have weight zero.",
        "",
        "The full-CDQ reference uses the unrounded CRITIC weights "
        f"({', '.join(f'{metric} {weight:.4f}' for metric, weight in baseline_weights.items())}, rounded here). "
        "See the [weighting method](../cdq_weights/REPORT.md#formulation).",
        "",
        f"Mean full CDQ is **{baseline.mean():.4f}**. Mean CDQ− is the average subset score "
        "across the same systems. Error is CDQ− minus full CDQ. "
        "MAE measures average absolute score change, "
        "RMSE emphasizes larger changes, and Spearman measures ranking agreement. "
        "These are in-sample measures of agreement with full CDQ. Architectural quality "
        "would require an independent reference.",
    ]
    headings = {5: "Remove one metric", 4: "Remove two metrics", 3: "Remove three metrics"}
    for count, group in summary.groupby("retained_count", sort=False):
        lines.extend([
            "",
            f"## {headings[count]}",
            "",
            "| Removed | Mean CDQ− | MAE | RMSE | Mean error | Max absolute error | Spearman |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ])
        for row in group.itertuples():
            lines.append(
                f"| {row.removed_metrics} | {row.mean_cdq_minus:.4f} | {row.mae:.4f} | "
                f"{row.rmse:.4f} | {row.mean_error:+.4f} | {row.max_absolute_error:.4f} | "
                f"{row.spearman:.4f} |"
            )
    lines.extend([
        "",
        "## How many metrics to keep",
        "",
        "| Retained count | Best subset by MAE | Best MAE | Median subset MAE | "
        "Worst MAE | Spearman for best MAE subset |",
        "| ---: | --- | ---: | ---: | ---: | ---: |",
    ])
    for count, group in summary.groupby("retained_count", sort=False):
        best, worst = group.iloc[0], group.iloc[-1]
        lines.append(
            f"| {count} | {best.retained_metrics} | {best.mae:.4f} | "
            f"{group.mae.median():.4f} | {worst.mae:.4f} | {best.spearman:.4f} |"
        )
    five, four, three = (
        summary.loc[summary.retained_count.eq(count)].iloc[0] for count in (5, 4, 3)
    )
    three_rank = summary.loc[summary.retained_count.eq(3)].nlargest(1, "spearman").iloc[0]
    chm_four = summary.loc[summary.removed_metrics.eq("SM, CHD")].iloc[0]
    no_cohesion = summary.loc[summary.removed_metrics.eq("CHD, CHM")].iloc[0]
    lines.extend([
        "",
        f"**Four metrics are the practical compromise for this cohort** if saving two "
        f"metric calculations is worth a mean score change of {four.mae:.4f}. "
        f"Keep {four.retained_metrics}. Moving from five to four raises the best MAE "
        f"by {four.mae - five.mae:.4f}. Moving from four to three raises it by a further "
        f"{three.mae - four.mae:.4f} and drops Spearman from {four.spearman:.4f} "
        f"to {three.spearman:.4f}.",
        "",
        f"If ranking fidelity is the priority, drop only {five.removed_metrics} "
        f"(Spearman {five.spearman:.4f}). With a hard limit of three metrics, "
        f"{three_rank.retained_metrics} gives the best rank agreement "
        f"(Spearman {three_rank.spearman:.4f}, MAE {three_rank.mae:.4f}), "
        f"while {three.retained_metrics} gives the lowest score error "
        f"(MAE {three.mae:.4f}).",
        "",
        "All three lowest-MAE subsets retain NED and ICP-. Dropping NED alone "
        "changes both scores and rankings the most among single removals. The two "
        "best four-metric subsets differ only in which cohesion metric they keep: "
        f"MAE is {four.mae:.4f} when keeping CHD and {chm_four.mae:.4f} when keeping CHM. "
        f"The gap of {chm_four.mae - four.mae:.4f} is negligible, "
        "so either CHD or CHM can be chosen. Dropping both cohesion metrics "
        f"raises MAE to {no_cohesion.mae:.4f} and lowers Spearman to {no_cohesion.spearman:.4f}. "
        "The study uses metric count as the measure of simplification. "
        "Runtime savings were not measured.",
        "",
        "[Subset weights and aggregate errors](subsets.csv) · "
        "[Per-system CDQ and errors](scores.csv)",
        "",
        "Reproduce with `uv run python -m scripts.cdq_ablation` from the repository root.",
    ])
    (OUTPUT_DIR / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    review = pd.read_csv(RESULTS_DIR / "ms_results_review.csv").set_index("system_id")
    raw = review.loc[review.include_in_correlation.eq("yes")].rename(columns=COLUMNS)
    utility = utilities(raw)
    if utility.isna().any().any():
        raise ValueError("Every included system must have six metric values.")
    utility = utility.rename(columns={"ICP": "ICP-"})
    baseline_weights = critic_minmax(utility)
    baseline = cdq(utility, baseline_weights)

    results, scores = [], []
    for removed_count in range(1, 4):
        for removed in combinations(utility.columns, removed_count):
            result, details = evaluate_subset(utility, baseline, removed)
            results.append(result)
            scores.append(details)
    summary = pd.DataFrame(results).sort_values(
        ["retained_count", "mae", "removed_metrics"], ascending=[False, True, True]
    )
    system_scores = pd.concat(scores).reset_index()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUTPUT_DIR / "subsets.csv", index=False, float_format="%.10f")
    system_scores.to_csv(OUTPUT_DIR / "scores.csv", index=False, float_format="%.10f")
    write_report(summary, baseline_weights, baseline)


if __name__ == "__main__":
    main()

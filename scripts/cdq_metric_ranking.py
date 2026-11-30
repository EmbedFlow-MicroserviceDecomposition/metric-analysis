"""Rank the CDQ metrics with SAW and TOPSIS using CRITIC weights.

Metrics are the rows (alternatives) and the reviewed systems are equally weighted
columns. Values are the utilities from cdq_weights.py, where 1 is best.
Output: benchmarks/cdq_weights/metric_ranking.csv.
"""

import numpy as np
import pandas as pd

from cdq_weights import COLUMNS, OUT_DIR, RESULTS_DIR, critic_minmax, utilities


def saw(x, weights):
    """Mean of the max-normalised values of each row, times the row's weight."""
    return (x / x.max()).mean(axis=1) * weights


def topsis(x, weights):
    """Closeness of each weighted row to the ideal row, all columns higher is better."""
    v = (x / np.sqrt((x ** 2).sum())).mul(weights, axis=0)
    to_best = np.sqrt(((v - v.max()) ** 2).sum(axis=1))
    to_worst = np.sqrt(((v - v.min()) ** 2).sum(axis=1))
    return to_worst / (to_best + to_worst)


def main():
    review = pd.read_csv(RESULTS_DIR / "ms_results_review.csv").set_index("system_id")
    u = utilities(review[review.include_in_correlation == "yes"].rename(columns=COLUMNS))
    weights = critic_minmax(u)

    table = pd.DataFrame({
        "critic_weight": weights,
        "saw_score": saw(u.T, weights),
        "topsis_score": topsis(u.T, weights),
    })
    for method in ("saw", "topsis"):
        table[f"{method}_rank"] = table[f"{method}_score"].rank(ascending=False).astype(int)
    table = table.sort_values("topsis_rank").rename_axis("metric")
    table.to_csv(OUT_DIR / "metric_ranking.csv", float_format="%.4f")
    print(table.round(4))


if __name__ == "__main__":
    main()

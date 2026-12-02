"""Compare reduced, bounded CDQ scores with the published six-metric CDQ."""

import argparse
from itertools import combinations
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from scripts.cdq_weights import (
    COLUMNS,
    METRICS,
    OUT_DIR as WEIGHTS_DIR,
    RESULTS_DIR,
    utilities,
    without_default_cohesion,
)

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

OUTPUT_DIR = WEIGHTS_DIR.parent / "cdq_dimensionality"
SEED = 42
REPEATS = 30
FOLDS = 5
METHODS = ("renormalized", "convex", "bounded_affine")


def nonempty_subsets(n):
    return tuple(subset for size in range(1, n + 1) for subset in combinations(range(n), size))


SUBSETS = nonempty_subsets(len(METRICS))
ACTIVE_SETS = nonempty_subsets(len(METRICS) + 2)
SIZES = np.array([len(subset) for subset in SUBSETS])
MASKS = np.array([sum(1 << column for column in subset) for subset in SUBSETS])
ACTIVE_MASKS = np.array([sum(1 << column for column in subset) for subset in ACTIVE_SETS])
CONSTANTS_MASK = (1 << len(METRICS)) | (1 << (len(METRICS) + 1))
ALLOWED_MASKS = np.stack((MASKS, MASKS | CONSTANTS_MASK))
FACES = (ALLOWED_MASKS[:, :, None] & ACTIVE_MASKS) == ACTIVE_MASKS


def subset_name(index):
    return "+".join("ICP-" if METRICS[j] == "ICP" else METRICS[j] for j in SUBSETS[index])


def renormalized_weights(reference):
    included = np.array([[j in subset for j in range(len(reference))] for subset in SUBSETS])
    weights = included * reference
    return weights / weights.sum(axis=1, keepdims=True)


def refit_weights(x, y):
    """Solve both constrained least-squares problems by checking simplex faces."""
    # Weights on constant 1 and 0 give the intercept and unused upper-end headroom.
    x = np.column_stack((x, np.ones(len(y)), np.zeros(len(y))))
    weights = np.zeros((len(ACTIVE_SETS), x.shape[1]))
    losses = np.full(len(ACTIVE_SETS), np.inf)
    for index, (pivot, *rest) in enumerate(ACTIVE_SETS):
        # Eliminate the pivot coefficient via sum(weights) = 1.
        base = x[:, pivot]
        if rest:
            coefficients = np.linalg.lstsq(x[:, rest] - base[:, None], y - base, rcond=None)[0]
        else:
            coefficients = np.empty(0)
        active = np.r_[1 - coefficients.sum(), coefficients]
        if active.min() < -1e-12:
            continue
        active = np.maximum(active, 0)
        weights[index, [pivot, *rest]] = active / active.sum()
        losses[index] = np.mean((x @ weights[index] - y) ** 2)

    nearest = np.where(FACES, losses, np.inf).argmin(axis=2)
    return weights[nearest, :-1]


def predict(x, weights):
    return x @ weights[..., :-1].swapaxes(-1, -2) + weights[..., -1][..., None, :]


def folds(n, rng):
    for test in np.array_split(rng.permutation(n), FOLDS):
        train = np.setdiff1d(np.arange(n), test)
        yield train, test


def select_by_size(losses):
    return np.where(SIZES[None, :] == np.arange(1, len(METRICS) + 1)[:, None],
                    losses, np.inf).argmin(axis=1)


def cross_validate(x, y, renormalized):
    """Return fixed-subset and nested-selection predictions on outer test rows."""
    rng = np.random.default_rng(SEED)
    fixed = np.empty((len(METHODS), REPEATS, len(y), len(SUBSETS)))
    fixed[0] = x @ renormalized.T
    nested = np.empty((len(METHODS), REPEATS, len(y), len(METRICS)))
    selected = np.empty((len(METHODS), REPEATS, FOLDS, len(METRICS)), dtype=int)
    renormalized_errors = (fixed[0, 0] - y[:, None]) ** 2
    for repeat in range(REPEATS):
        for fold, (train, test) in enumerate(folds(len(y), rng)):
            train_x, train_y = x[train], y[train]
            losses = np.zeros((2, len(SUBSETS)))
            for inner_train, validation in folds(len(train), rng):
                weights = refit_weights(train_x[inner_train], train_y[inner_train])
                residuals = predict(train_x[validation], weights) - train_y[validation, None]
                losses += (residuals ** 2).sum(axis=1)
            chosen = (select_by_size(renormalized_errors[train].sum(axis=0)),
                      *(select_by_size(method_losses) for method_losses in losses))
            refitted = fixed[1:, repeat]
            refitted[:, test] = predict(x[test], refit_weights(train_x, train_y))
            for method, predictions in enumerate(fixed):
                nested[method, repeat, test] = predictions[repeat][np.ix_(test, chosen[method])]
                selected[method, repeat, fold] = chosen[method]
    return fixed, nested, selected


def agreement(y, predictions):
    """Summarize scores and ranks, with one full set of OOF scores per repeat."""
    errors = predictions - y[:, None]
    mse = (errors ** 2).mean(axis=0)
    ranks = pd.DataFrame(predictions).rank(ascending=False)
    reference_rank = pd.Series(y).rank(ascending=False)
    top = np.argsort(-y, kind="stable")[:10]
    predicted_top = np.argsort(-predictions, axis=0, kind="stable")[:10]
    absolute = np.abs(errors)
    return {
        "r2": 1 - mse / y.var(),
        "rmse": np.sqrt(mse),
        "mae": absolute.mean(axis=0),
        "p90_absolute_error": np.quantile(absolute, 0.90, axis=0),
        "max_absolute_error": absolute.max(axis=0),
        "within_0_02": (absolute <= 0.02).mean(axis=0),
        "spearman": ranks.corrwith(reference_rank).to_numpy(),
        "top10_shared": np.isin(predicted_top, top).sum(axis=0),
        "max_rank_shift": ranks.sub(reference_rank, axis=0).abs().max().to_numpy(),
    }


def summarize(y, predictions):
    scores = pd.DataFrame(agreement(y, predictions.transpose(1, 0, 2).reshape(len(y), -1)))
    by_repeat = scores.to_numpy().reshape(predictions.shape[0], predictions.shape[2], -1)
    summary = pd.DataFrame(by_repeat.mean(axis=0), columns=scores.columns)
    r2 = by_repeat[:, :, scores.columns.get_loc("r2")]
    summary["r2_split_p05"], summary["r2_split_p95"] = np.quantile(r2, [0.05, 0.95], axis=0)
    return summary


def evaluate(cohort, u, reference, renormalized):
    x = u[METRICS].to_numpy()
    y = x @ reference
    fixed, nested, selected = cross_validate(x, y, renormalized)
    models = (np.column_stack((renormalized, np.zeros(len(SUBSETS)))), *refit_weights(x, y))
    details, frontiers = [], []
    for method, name in enumerate(METHODS):
        candidates = summarize(y, fixed[method])
        candidates.insert(0, "subset", [subset_name(i) for i in range(len(SUBSETS))])
        candidates.insert(0, "size", SIZES)
        candidates.insert(0, "method", name)
        for j, metric in enumerate(METRICS):
            candidates[f"weight_{metric}"] = models[method][:, j]
        candidates["intercept"] = models[method][:, -1]
        best = select_by_size(-candidates.r2.to_numpy())
        summary = summarize(y, nested[method])
        summary.insert(0, "size", np.arange(1, len(METRICS) + 1))
        summary.insert(0, "method", name)
        summary.insert(0, "systems", len(y))
        summary.insert(0, "cohort", cohort)
        summary["best_fixed_subset"] = candidates.subset.iloc[best].to_numpy()
        summary["best_fixed_r2"] = candidates.r2.iloc[best].to_numpy()
        summary["best_fixed_selection_share"] = (selected[method] == best).mean(axis=(0, 1))
        details.append(candidates)
        frontiers.append(summary)
    return pd.concat(details, ignore_index=True), pd.concat(frontiers, ignore_index=True)


def pca_diagnostics(x, reference):
    centered = x - x.mean(axis=0)
    contributions = centered * reference
    target = contributions.sum(axis=1)
    matrices = {"standardized_utilities": centered / x.std(axis=0, ddof=1),
                "weighted_contributions": contributions}
    rows = []
    for scale, matrix in matrices.items():
        values, vectors = np.linalg.eigh(np.cov(matrix, rowvar=False))
        values, vectors = values[::-1], vectors[:, ::-1]
        scores = matrix @ vectors
        target_share = (scores.T @ target) ** 2 / ((scores ** 2).sum(axis=0) * (target @ target))
        for j, value in enumerate(values):
            rows.append({
                "scale": scale,
                "component": j + 1,
                "eigenvalue": value,
                "variance_share": value / values.sum(),
                "cumulative_variance_share": values[:j + 1].sum() / values.sum(),
                "cumulative_cdq_variance_share": target_share[:j + 1].sum(),
                **dict(zip(METRICS, vectors[:, j])),
            })
    return pd.DataFrame(rows)


def comparison_scores(raw, x, y, candidates):
    scores = pd.DataFrame({"name": raw.name, "calls": raw.calls, "cdq_6": y}, index=raw.index)
    for size in (3, 4):
        eligible = candidates[(candidates.method == "bounded_affine") & (candidates["size"] == size)]
        winner = eligible.loc[eligible.r2.idxmax()]
        weights = winner[[f"weight_{metric}" for metric in METRICS]].to_numpy(dtype=float)
        scores[f"cdq_{size}"] = winner.intercept + x @ weights
        scores[f"cdq_{size}_error"] = scores[f"cdq_{size}"] - scores.cdq_6
    for size in (6, 3, 4):
        scores[f"rank_{size}"] = scores[f"cdq_{size}"].rank(ascending=False)
    return scores.sort_values("cdq_6", ascending=False, kind="stable")


def plot_coverage(pca, validation, path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.6, 4.5), layout="constrained")
    for scale, label, color in (
        ("standardized_utilities", "Standardized utilities", "#49589b"),
        ("weighted_contributions", "Weighted contributions", "#a64f23"),
    ):
        group = pca[pca.scale == scale]
        left.plot(group.component, group.cumulative_variance_share, "o-", label=label, color=color)
    left.set(title="PCA across all six inputs", xlabel="Principal components", ylabel="Cumulative variance")
    main = validation[validation.cohort == "reviewed"]
    for method, label, color, marker in (
        ("renormalized", "Published weights, rescaled", "#49589b", "s"),
        ("convex", "Refit, original endpoints", "#a64f23", "^"),
        ("bounded_affine", "Refit, calibrated baseline", "#00766a", "o"),
    ):
        group = main[(main.method == method) & (main["size"] >= 2)]
        right.plot(group["size"], group.r2, marker=marker, label=label, color=color)
        right.fill_between(group["size"], group.r2_split_p05, group.r2_split_p95,
                           alpha=0.15, color=color)
    right.set(title="CDQ agreement on held-out systems", xlabel="Metrics measured", ylabel="Held-out $R^2$")
    left.set(xticks=range(1, 7), ylim=(0.30, 1.02))
    right.set(xticks=range(2, 7), ylim=(min(main[main["size"] >= 2].r2_split_p05) - 0.05, 1.02))
    for ax in (left, right):
        ax.axvspan(3, 4, color="#e1e5ec", alpha=0.35, zorder=0)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="y", alpha=0.22)
        ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="none")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def plot_scores(scores, candidates, path):
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.7), layout="constrained", sharex=True, sharey=True)
    score_columns = scores[["cdq_6", "cdq_3", "cdq_4"]]
    low, high = score_columns.min().min() - 0.025, score_columns.max().max() + 0.025
    top = scores.index.isin(scores.head(10).index)
    for ax, size in zip(axes, (3, 4)):
        eligible = candidates[(candidates.method == "bounded_affine") & (candidates["size"] == size)]
        winner = eligible.loc[eligible.r2.idxmax()]
        ax.fill_between([low, high], [low - 0.02, high - 0.02], [low + 0.02, high + 0.02],
                        color="#dce6e3", label="±0.02 CDQ")
        ax.plot([low, high], [low, high], color="#536b66", linestyle="--", linewidth=1)
        ax.scatter(scores.cdq_6[~top], scores[f"cdq_{size}"][~top], s=23, alpha=0.7,
                   color="#00766a", edgecolors="white", linewidth=0.4, label="Other systems")
        ax.scatter(scores.cdq_6[top], scores[f"cdq_{size}"][top], s=33, color="#a64f23",
                   marker="D", edgecolors="white", linewidth=0.5, label="CDQ₆ top 10")
        worst = scores[f"cdq_{size}_error"].abs().idxmax()
        ax.annotate(worst, (scores.at[worst, "cdq_6"], scores.at[worst, f"cdq_{size}"]),
                    xytext=(-12, 18), textcoords="offset points", ha="right", fontsize=8,
                    color="#303e3b", arrowprops={"arrowstyle": "-", "color": "#536b66", "lw": 0.7})
        ax.set(title=f"{size} metrics · {winner.subset.replace('+', ', ')}",
               xlabel="Six-metric CDQ", xlim=(low, high), ylim=(low, high), aspect="equal")
        ax.grid(alpha=0.19)
    axes[0].set_ylabel("Reduced CDQ")
    axes[1].legend(loc="lower right", frameon=True, facecolor="white", edgecolor="none")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=OUTPUT_DIR)
    out = parser.parse_args().out_dir
    out.mkdir(parents=True, exist_ok=True)

    review = pd.read_csv(RESULTS_DIR / "ms_results_review.csv").set_index("system_id")
    raw = review[review.include_in_correlation == "yes"].rename(columns=COLUMNS).sort_index()
    u = utilities(raw)
    if not raw.index.is_unique or u.isna().any().any():
        raise ValueError("Reviewed systems must have unique IDs and all six utilities")
    reference = pd.read_csv(WEIGHTS_DIR / "weights_recommended.csv", index_col=0).loc[METRICS, "weight"]
    if not np.isclose(reference.sum(), 1, atol=0.0003) or (reference <= 0).any():
        raise ValueError("Published weights must be positive and sum to one within rounding error")
    reference = (reference / reference.sum()).to_numpy()
    x = u[METRICS].to_numpy()
    y = x @ reference
    published = pd.read_csv(WEIGHTS_DIR / "scores.csv", index_col=0).loc[u.index, "cdq_critic_minmax"]
    max_gap = np.abs(y - published.to_numpy()).max()
    if max_gap > 0.0002:
        raise ValueError(f"Reconstructed six-metric CDQ differs from the published score by {max_gap:.6f}")
    print(f"Maximum gap from published scores (four decimal places): {max_gap:.6f}")

    renormalized = renormalized_weights(reference)
    candidates, main_validation = evaluate("reviewed", u, reference, renormalized)
    scenarios = {
        "with_recorded_calls": u[raw.calls > 0],
        "without_default_cohesion": utilities(without_default_cohesion(raw)).dropna(),
    }
    sensitivity = [evaluate(name, data, reference, renormalized)[1] for name, data in scenarios.items()]
    validation = pd.concat([main_validation, *sensitivity], ignore_index=True)
    pca = pca_diagnostics(x, reference)
    scores = comparison_scores(raw, x, y, candidates)
    for filename, frame in (
        ("subsets", candidates), ("validation", validation), ("pca", pca), ("system_scores", scores),
    ):
        frame.to_csv(out / f"{filename}.csv", index=filename == "system_scores", float_format="%.8f")
    plot_coverage(pca, validation, out / "coverage.png")
    plot_scores(scores, candidates, out / "score_agreement.png")


if __name__ == "__main__":
    main()

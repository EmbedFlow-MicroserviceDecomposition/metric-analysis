# How many metrics does CDQ need?

## Decision

**Use IFN, ICP−, NED and CHM as the four-metric approximation** when the goal is to reproduce the numerical six-metric CDQ with fewer inputs. On the 84 reviewed systems, a calibrated four-metric model retained **96.84%** of the reference score's variation in nested cross-validation. With three metrics, coverage fell to **88.21%**. Adding the fourth metric raised coverage by **8.63 percentage points** and cut RMSE from **0.0426 to 0.0221** on the 0–1 scale.

Use **IFN, NED and CHM** if you can measure only three inputs and need a coarse score. The best triple also changed when the analysis was restricted to systems with recorded calls. For a four-metric score that must still map all-zero utilities to 0 and all-one utilities to 1, or when preserving rank matters more than matching scores, **IFN, ICP−, NED and CHD** is the stronger candidate. If you also need most scores tightly clustered around the reference, dropping only SM gave **99.95%** coverage and stayed within 0.02 on every held-out system in this benchmark.

| Scoring rule | 3 metrics held-out $R^2$ | 4 metrics held-out $R^2$ | 5 metrics held-out $R^2$ |
| :--- | ---: | ---: | ---: |
| Published weights rescaled to sum to 1 | 46.79% | 81.02% | 98.65% |
| Refit with original 0 and 1 endpoints | 81.02% | 94.67% | 98.64% |
| **Refit with a calibrated baseline** | **88.21%** | **96.84%** | **99.95%** |

These are estimates for choosing and fitting a subset on training systems. The formulas below are the versions fitted for use after the comparison. The original benchmark found that sparse extraction evidence can inflate the full CDQ. Agreement with that score carries over its measurement limits. [Source CDQ report](../cdq_weights/REPORT.md#5-systems-with-little-evidence-rank-highest)

## What the coverage percentage measures

The reference is the published min-max CRITIC weighted sum $y=\sum_{m=1}^6 w_m u_m$. I reused all six utility transforms and the weights reported to four decimals. The reconstructed scores differ from the published score file by at most **0.000094**. Each system is one observation. The cohort consists of the 84 systems marked `yes`, with the source definitions for static ICP− and NED bounds 5–47. [CDQ formulation](../cdq_weights/REPORT.md#formulation) · [Reviewed rows](../metric_results/ms_results_review.csv) · [Weights](../cdq_weights/weights_recommended.csv) · [Published scores](../cdq_weights/scores.csv)

For test predictions $\hat y_i$ from a reduced model, coverage is the coefficient of determination

$$R^2_{\mathrm{held\ out}}=1-\frac{\sum_i (y_i-\hat y_i)^2}{\sum_i(y_i-\bar y)^2}.$$

For example, 96.84% means the squared errors of the reduced score amount to **3.16%** of the squared variation of the reference around its mean. A negative $R^2$ indicates higher squared error than assigning the reference mean to every system. Agreement in score units and agreement in system ranks are reported separately.

### What the eigenvalues show

I decomposed two covariance matrices as $V\Lambda V^\top$, one for standardized utilities and one for weighted contributions $w_m u_m$. For the first $k$ principal components, input variance retained is $\sum_{j=1}^k\lambda_j / \sum_{j=1}^6\lambda_j$. Standardized PCA gives each input equal variance before decomposition. Weighted PCA emphasizes variation at the scale the six metrics contribute to CDQ. [PCA methods](https://doi.org/10.1098/rsta.2015.0202)

| PCA quantity | First 3 components | First 4 components |
| :--- | ---: | ---: |
| Standardized utility variance retained | 80.39% | 91.04% |
| Weighted contribution variance retained | 92.50% | 98.42% |
| Reference CDQ variance retained by weighted PCA on this corpus | 96.36% | 99.96% |

The standardized eigenvalues were **2.451, 1.352, 1.020, 0.639, 0.380 and 0.158**. The last row projects the centered reference score onto the weighted component scores. Those components are linear combinations of the six inputs, so computing them still uses all six metrics. To reduce what must be measured, the subset comparison below fits directly on the original utilities. [Eigenvalues and loadings](pca.csv)

![Cumulative PCA variance and held-out CDQ score agreement by number of input metrics](coverage.png)

*Figure 1. The left panel measures variance retained by components computed from all six inputs. The right panel measures score agreement when only the specified number of original metrics is measured. The bands show the 5th to 95th percentiles across cross-validation splits.*

## Comparing actual metric subsets

For every subset $S$, I compared three ways to construct $\widehat{CDQ}_S=a+\sum_{m\in S} b_m u_m$:

1. **Rescaled weights.** Set $a=0$ and $b_m=w_m/\sum_{j\in S}w_j$.
2. **Original endpoints.** Minimize training squared error with $a=0$, $b_m\geq0$ and $\sum b_m=1$. This retains a weighted average of the observed utilities.
3. **Calibrated baseline.** Minimize the same error with $a\geq0$, $b_m\geq0$ and $a+\sum b_m\leq1$. The score stays in [0, 1] and is nondecreasing in each utility. The fitted intercept and coefficient sum set the attainable endpoints.

For the calibrated variant, the constraints are equivalent to fitting a weighted average that can also use the constants 1 and 0. Their weights are $a$ and $1-a-\sum b_m$. The script minimizes least squares on each feasible face of the weight simplex and chooses the fit with the lowest training error.

The analysis enumerated all 20 triples and 15 quadruples, along with the other subset sizes. For each of 30 outer five-fold repeats, the refits used inner five-fold validation on the training systems to select the subset with the lowest squared error. Rescaled weights are fixed, so they used training error for subset selection. The selected refits were trained on the whole outer training fold. Each outer repeat then contributed one out-of-fold prediction per system. Reported score and rank diagnostics are averaged across those repeats. The split ranges describe variability under different fold assignments of the same systems. [Nested cross-validation](https://doi.org/10.1186/1471-2105-7-91)

| Calibrated model diagnostic | 3 metrics | 4 metrics | 5 metrics |
| :--- | ---: | ---: | ---: |
| $R^2$, mean | 88.21% | **96.84%** | 99.95% |
| $R^2$, 5th–95th split percentiles | 86.74–90.48% | 96.46–97.16% | 99.95–99.96% |
| RMSE | 0.0426 | **0.0221** | 0.0027 |
| Mean absolute error | 0.0294 | **0.0166** | 0.0018 |
| 90th percentile absolute error | 0.0619 | **0.0329** | 0.0034 |
| Scores within 0.02 | 48.8% | **70.6%** | 100.0% |
| Spearman rank correlation | 0.930 | **0.968** | 0.999 |
| Shared top 10, mean count | 8.77 | **9.30** | 10.00 |
| Largest absolute rank shift per repeat, mean | 33.5 | **23.3** | 4.0 |

The 0.02 tolerance is an illustrative two-point error on a 0–100 scale. Even at 96.84% coverage, nearly three in ten four-metric scores exceeded this tolerance. Ranks used average ranks for ties, with system ID breaking any tie at the top-10 cutoff. [Validation data](validation.csv)

### Formulas to use

Select a fixed subset using the scores from repeated cross-validation and fit its coefficients on all 84 reviewed systems. The calibrated formulas use $u_{IFN}=1/(1+\ln(1+IFN))$, $u_{ICP}=1-ICP^{-}$, $u_{NED}=1-NED$ and $u_{CHM}=CHM$. The alternative with CHD uses $u_{CHD}=CHD$.

$$\widehat{CDQ}_3=0.201195+0.228753\,u_{IFN}+0.263240\,u_{NED}+0.227999\,u_{CHM}.$$

$$\widehat{CDQ}_4=0.077404+0.197378\,u_{IFN}+0.143427\,u_{ICP}+0.252152\,u_{NED}+0.268825\,u_{CHM}.$$

The four-metric formula ranges from about **0.077 to 0.939** over all possible utility inputs. NED had the largest published weight, CHD and CHM had a utility correlation of 0.84, and SM varied little on the published utility scale. These properties help explain why the calibrated fits can drop SM and use one cohesion metric. The five-metric result shows that dropping SM alone accounts for very little loss of fidelity on this corpus. [Source metric diagnostics](../cdq_weights/REPORT.md#1-what-drives-each-weight)

| Fixed candidate on the reviewed cohort | Scoring rule | Cross-validated $R^2$ | Spearman | Shared top 10 |
| :--- | :--- | ---: | ---: | ---: |
| IFN, NED, CHM | Calibrated | **90.22%** | 0.934 | 8.60 |
| IFN, NED, CHD | Calibrated | 87.60% | 0.941 | 9.00 |
| IFN, ICP−, NED, CHM | Calibrated | **97.10%** | 0.969 | 9.00 |
| IFN, ICP−, NED, CHD | Calibrated | 96.81% | 0.974 | 10.00 |
| IFN, ICP−, NED, CHD | Original endpoints | 95.12% | 0.975 | 10.00 |

The fixed-subset results use the same corpus that was used to identify the leading formulas. Use the nested results for estimating the performance of the selection procedure. The calibrated four-metric CHM subset was selected in **78%** of outer folds. The CHD variant's comparable score coverage and higher rank agreement make the choice of cohesion metric depend on the use case. The fitted weights for the original-endpoint option are **0.20734 IFN, 0.18615 ICP−, 0.27509 NED and 0.33142 CHD**, applied to utilities. [All candidate results and coefficients](subsets.csv)

![Six-metric scores against the two fixed calibrated reduced scores for each reviewed system](score_agreement.png)

*Figure 2. Scores from the fixed formulas fitted on all 84 reviewed systems. The diagonal is exact agreement and the shaded region is ±0.02. The labeled systems have the largest absolute error for each formula. Under the four-metric formula, MS003 moves from 0.650 to 0.716 and MS121 moves from rank 47 to 23.* [System-level data](system_scores.csv)

## Sensitivity to the quality of the source evidence

I repeated subset selection and validation in two scenarios from the source report. For recorded calls I kept the original score inputs and excluded systems with zero calls. For cohesion I removed the default scores given to services with fewer than two distinct operations, recomputed both cohesion metrics from the remaining services, and excluded four systems left without a cohesion value. The cohesion test therefore changes the target scores as well as the cohort. Both scenarios keep the same six reference weights. [Source sensitivity checks](../cdq_weights/REPORT.md#4-sensitivity)

| Calibrated model cohort | Systems | 3-metric $R^2$ | Best fixed triple | 4-metric $R^2$ | Best fixed quartet |
| :--- | ---: | ---: | :--- | ---: | :--- |
| All reviewed | 84 | 88.21% | IFN, NED, CHM | 96.84% | IFN, ICP−, NED, CHM |
| With recorded calls | 68 | 88.52% | ICP−, NED, CHD | 95.92% | IFN, ICP−, NED, CHM |
| Cohesion recomputed without defaults | 80 | 92.87% | IFN, NED, CHM | 96.73% | IFN, ICP−, NED, CHM |

The four-metric choice was stable across these scenarios. These estimates describe fidelity to the corpus CDQ under the reported extraction and metric definitions. Application to new decompositions or to rankings used for decisions needs validation on systems outside this corpus. Dropping two of six inputs is a 33% reduction in metrics measured. The runtime savings depend on which extraction steps those metrics share. [Full sensitivity results](validation.csv)

## Reproduce

Run the analysis from the repository root.

```bash
uv run python -m scripts.cdq_dimensionality
```

The script uses seed 42 and regenerates the figures and four CSVs in this directory. Pass `--out-dir` to write to a different directory. `validation.csv` contains nested estimates and subset selection frequency. `subsets.csv` contains fixed-subset validation results and full-cohort coefficients, with `ICP` referring to ICP−. `pca.csv` contains eigenvalues and eigenvectors, whose signs are arbitrary. `system_scores.csv` contains the two fitted calibrated scores, their signed differences from the reconstructed six-metric score, and the corresponding ranks.

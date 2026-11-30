# Weights for Composite Decomposition Quality (CDQ)

## Summary

Weights derived from the **84 systems marked `yes`** in [`ms_results_review.csv`](../metric_results/ms_results_review.csv):

| Metric | Direction | Weight | Bootstrap 95% | Range over all sensitivity tests | Equal |
| :--- | :--- | ---: | :--- | :--- | ---: |
| NED | lower | **0.2493** | 0.217 – 0.267 | 0.229 – 0.271 | 0.1667 |
| IFN | lower | **0.1815** | 0.155 – 0.206 | 0.142 – 0.215 | 0.1667 |
| ICP- | lower | **0.1649** | 0.125 – 0.197 | 0.145 – 0.199 | 0.1667 |
| CHD | higher | **0.1545** | 0.133 – 0.172 | 0.134 – 0.166 | 0.1667 |
| CHM | higher | **0.1522** | 0.128 – 0.170 | 0.134 – 0.162 | 0.1667 |
| SM | higher | **0.0976** | 0.090 – 0.151 | 0.084 – 0.128 | 0.1667 |

- Method: CRITIC on min-max scaled utilities.
- NED has the largest weight and SM the smallest in every sensitivity test. The order of the other four is not settled.
- The weights measure how much each metric **separates these systems without repeating another metric**. They do not measure architectural importance.
- **BCP has no weight here** because the corpus does not compute it. These are six-metric weights.
- Before using CDQ to rank systems, read [finding 5](#5-systems-with-little-evidence-rank-highest): the top of the ranking is driven by missing evidence.

System rankings by CDQ and TOPSIS are in [RANKING.md](RANKING.md).

## Formulation

### CDQ

For system $d$ and metrics $\mathcal{M} = \{SM, IFN, ICP^-, NED, CHD, CHM\}$:

$$CDQ(d) = \sum_{m \in \mathcal{M}} w_m\,u_m(d), \qquad \sum_m w_m = 1$$

Each utility $u_m \in [0,1]$, where 1 is best:

$$u_{SM} = \frac{SM+1}{2},\quad u_{IFN} = \frac{1}{1+\ln(1+IFN)},\quad u_{ICP} = 1-ICP^-,\quad u_{NED} = 1-NED,\quad u_{CHD} = CHD,\quad u_{CHM} = CHM$$

With the derived weights:

$$CDQ = 0.0976\,u_{SM} + 0.1815\,u_{IFN} + 0.1649\,u_{ICP} + 0.2493\,u_{NED} + 0.1545\,u_{CHD} + 0.1522\,u_{CHM}$$

The utility functions are those of `docs/draft_paper.tex`. All 84 systems have all six metrics, so the paper's neutral prior for missing metrics is not needed.

### Weights (CRITIC)

CRITIC (Diakoulaki et al., 1995) over $n = 84$ systems:

1. Scale each utility column: $x_{im} = \dfrac{u_{im} - \min_i u_{im}}{\max_i u_{im} - \min_i u_{im}}$
2. Contrast: $\sigma_m$, the standard deviation of column $m$.
3. Conflict: $R_m = \sum_{k} (1 - r_{mk})$, where $r_{mk}$ is the Pearson correlation.
4. Information: $C_m = \sigma_m R_m$
5. Weight: $w_m = C_m / \sum_k C_k$

Scaling is used only to derive weights; CDQ itself uses the unscaled utilities.

## Data

- 102 rows in the review file: 84 included, 18 excluded (15 with one scored partition, MS076 with no metrics, MS011 and MS017; reasons in `review_notes`).
- The included values equal those in `claude_code/summary.csv`.
- NED uses bounds 5–47. ICP- is static and unweighted.

## Findings

### 1. What drives each weight

| Metric | Mean raw value | Utility std. dev. | Scaled std. dev. | Conflict $R_m$ | Weight |
| :--- | ---: | ---: | ---: | ---: | ---: |
| SM | 0.058 | 0.029 | 0.148 | 4.67 | 0.098 |
| IFN | 3.491 | 0.242 | 0.300 | 4.30 | 0.182 |
| ICP- | 0.117 | 0.231 | 0.231 | 5.05 | 0.165 |
| NED | 0.500 | 0.359 | 0.359 | 4.92 | 0.249 |
| CHD | 0.513 | 0.241 | 0.250 | 4.37 | 0.154 |
| CHM | 0.527 | 0.243 | 0.251 | 4.30 | 0.152 |

- NED has both high spread and low agreement with other metrics.
- CHD and CHM correlate at $r = 0.84$. Together they carry 0.31, against 0.33 under equal weights, so CRITIC only slightly reduces this overlap.

Pearson correlations of the utilities:

| | SM | IFN | ICP- | NED | CHD | CHM |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| SM | 1.00 | −0.18 | 0.22 | 0.48 | −0.10 | −0.09 |
| IFN | −0.18 | 1.00 | 0.09 | −0.08 | 0.44 | 0.44 |
| ICP- | 0.22 | 0.09 | 1.00 | 0.18 | −0.31 | −0.23 |
| NED | 0.48 | −0.08 | 0.18 | 1.00 | −0.23 | −0.25 |
| CHD | −0.10 | 0.44 | −0.31 | −0.23 | 1.00 | 0.84 |
| CHM | −0.09 | 0.44 | −0.23 | −0.25 | 0.84 | 1.00 |

The SM–ICP- correlation changes sign under Spearman (−0.28), so that relationship depends on a few extreme values.

### 2. SM barely affects CDQ

SM values lie between −0.17 and 0.23, and $(SM+1)/2$ squeezes them near 0.5. Its standard deviation as a utility is 0.029, about a twelfth of NED's. So although its weight is 0.098, it accounts for about **1%** of the weighted spread (weight × standard deviation, as a share of the total). NED accounts for 36%.

If SM should matter, change its utility function (for example, min-max over a fixed reference range). Raising its weight has little effect.

### 3. Comparison of weighting schemes

| Metric | Equal | Std. dev. | Entropy | CRITIC (unscaled) | **CRITIC min-max** |
| :--- | ---: | ---: | ---: | ---: | ---: |
| SM | 0.167 | 0.022 | 0.002 | 0.022 | **0.098** |
| IFN | 0.167 | 0.180 | 0.110 | 0.167 | **0.182** |
| ICP- | 0.167 | 0.172 | 0.073 | 0.188 | **0.165** |
| NED | 0.167 | 0.267 | 0.486 | 0.284 | **0.249** |
| CHD | 0.167 | 0.179 | 0.163 | 0.170 | **0.154** |
| CHM | 0.167 | 0.181 | 0.167 | 0.168 | **0.152** |

Min-max CRITIC is used because it accounts for correlation between metrics and does not let the narrow SM scale alone set SM's weight. Entropy puts almost half the weight on NED. This choice is a judgement call; no scheme is validated against an external measure of quality.

Effect on the ranking of the 84 systems, against equal weights:

| Scheme | Spearman correlation | Shared top 10 | Largest rank change |
| :--- | ---: | ---: | ---: |
| Standard deviation | 0.961 | 9 | 17 |
| Entropy | 0.735 | 7 | 44 |
| CRITIC (unscaled) | 0.936 | 9 | 24 |
| **CRITIC min-max** | **0.955** | **9** | **18** |

The derived weights change the ranking little compared with equal weights. The largest move is MS105, from 44th to 62nd.

### 4. Sensitivity

| Test | Systems | SM | IFN | ICP- | NED | CHD | CHM |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Main** | 84 | 0.098 | 0.182 | 0.165 | 0.249 | 0.154 | 0.152 |
| CHD, CHM without default scores | 80 | 0.117 | 0.212 | 0.168 | 0.230 | 0.139 | 0.134 |
| Only systems with calls between services | 68 | 0.099 | 0.142 | 0.199 | 0.232 | 0.165 | 0.162 |
| Without the 12 added systems | 72 | 0.102 | 0.190 | 0.176 | 0.240 | 0.150 | 0.142 |
| Without MS115 | 83 | 0.098 | 0.182 | 0.164 | 0.250 | 0.155 | 0.152 |
| NED bounds 5–20 | 84 | 0.100 | 0.186 | 0.175 | 0.229 | 0.156 | 0.153 |
| NED bounds 4–42 | 84 | 0.097 | 0.183 | 0.167 | 0.248 | 0.154 | 0.152 |
| All scored systems, ignoring the review | 101 | 0.084 | 0.215 | 0.145 | 0.250 | 0.161 | 0.145 |
| Spearman instead of Pearson | 84 | 0.105 | 0.171 | 0.168 | 0.271 | 0.142 | 0.144 |

- The largest shifts come from whether systems with no calls are kept (IFN and ICP-).
- NED bounds and MS115 matter little.
- Leaving out one system at a time, the biggest effect is **MS056** on SM (0.098 to 0.128). It has the lowest SM (−0.167) and so sets the scaling range.
- Bootstrap intervals use 5,000 resamples of systems. NED's interval overlaps no other metric's.

### 5. Systems with little evidence rank highest

| Rank | System | CDQ | Services with default CHD/CHM | Calls between services |
| ---: | :--- | ---: | :--- | ---: |
| 1 | MS028 besu | 0.841 | 36 of 39 | 0 |
| 2 | MS080 superdesk | 0.828 | 2 of 2 | 0 |
| 3 | MS010 amazon-ecs-java-microservices | 0.821 | 3 of 5 | 1 |
| 4 | MS079 eShopModernizing | 0.812 | 4 of 7 | 0 |
| 5 | MS078 clean-architecture-manga | 0.789 | 2 of 3 | 0 |
| 6 | MS059 examples | 0.787 | 6 of 7 | 0 |
| 7 | MS106 email-microapi | 0.767 | 4 of 13 | 4 |
| 8 | MS001 spring-petclinic-microservices | 0.760 | 3 of 5 | 6 |
| 9 | MS009 unishop-monolith-to-microservices | 0.752 | 2 of 4 | 0 |
| 10 | MS007 coolstore-microservice | 0.735 | 4 of 8 | 11 |

- Six of the top 10 have no calls between services, so IFN and ICP- take their best values.
- A service with fewer than two operations scores 1.0 on CHD and CHM. Of the 660 services in the included systems, 248 do.
- MS080 ranks second with no recorded interfaces at all.

Weights cannot fix this. Treat missing evidence as missing (the paper's prior of 0.5), or exclude such systems, before ranking.

## Questions about the review file

- **MS056, MS069, MS080 and MS105 are included**, although every service in them has default CHD and CHM. MS011 is excluded partly for that reason. Decide whether the rule should apply to all five.
- The default-score count here uses unique operation signatures, as CHD and CHM do. `services_under_2_interfaces` counts interfaces, and gives one service fewer (MS064).

## Compared with the earlier weights

The two earlier columns come from a preliminary analysis that is not part of this repository, so the script does not reproduce them.

| Metric | Paper tables (earlier) | Corpus, 73 systems (earlier) | **Corpus, 84 reviewed (now)** |
| :--- | ---: | ---: | ---: |
| SM | 0.112 | 0.099 | **0.098** |
| IFN | 0.075 | 0.189 | **0.182** |
| ICP | 0.185 | 0.174 | **0.165** |
| BCP | 0.131 | – | **–** |
| NED | 0.258 | 0.247 | **0.249** |
| CHD | 0.113 | 0.149 | **0.154** |
| CHM | 0.125 | 0.141 | **0.152** |

- The new corpus weights differ from the earlier corpus cross-check by about 0.01 at most.
- The paper-table weights score a different thing (outputs of decomposition methods, runtime ICP, NED bounds 5–20, with BCP). IFN differs most.
- **Do not copy the new weights into the paper's seven-metric tables without saying so.** They were derived on existing microservice systems, and have no BCP weight.

## Limitations

- Data-driven weights are not importance weights. For importance, collect expert judgements (for example with AHP).
- The weights depend on which systems are in the corpus. Freeze them before scoring a new decomposition.
- The inputs carry the limits in [`../metric_results/REPORT.md`](../metric_results/REPORT.md): extraction runs vary, and static references are heuristic.
- The intervals cover sampling of systems only, not extraction errors or the choice of scheme.

## Reproduce

```bash
uv run python scripts/cdq_weights.py
uv run python scripts/cdq_topsis.py
```

The seed is fixed; two runs printed identical output.

| File in this folder | Content |
| :--- | :--- |
| `weights_recommended.csv` | Weights, bootstrap and leave-one-out ranges |
| `weights_by_scheme.csv` | All schemes |
| `metric_diagnostics.csv`, `correlation.csv` | Drivers of the weights |
| `sensitivity.csv` | Sensitivity tests |
| `scores.csv`, `ranking_agreement.csv` | CDQ per system and ranking effects |

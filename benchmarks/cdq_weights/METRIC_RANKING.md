# Metric ranking with SAW and TOPSIS

The six metrics ranked using the CRITIC weights from [REPORT.md](REPORT.md), over the 84 reviewed systems. Both methods give the same order.

| Rank | Metric | CRITIC weight | SAW score | TOPSIS score |
| ---: | :--- | ---: | ---: | ---: |
| 1 | ICP- | 0.1649 | 0.1515 | 0.6806 |
| 2 | NED | 0.2493 | 0.1305 | 0.5556 |
| 3 | IFN | 0.1815 | 0.1148 | 0.4736 |
| 4 | CHM | 0.1522 | 0.0856 | 0.3283 |
| 5 | CHD | 0.1545 | 0.0845 | 0.3261 |
| 6 | SM | 0.0976 | 0.0549 | 0.1849 |

## Formulation

Each metric $m$ is a row and each system $i$ is a column. $u_{mi}$ is the utility (0 to 1, 1 is best), $w_m$ the CRITIC weight, and all $n = 84$ systems count equally.

**SAW** (Simple Additive Weighting):

$$S_m = w_m \cdot \frac{1}{n} \sum_{i=1}^{n} \frac{u_{mi}}{\max_k u_{ki}}$$

**TOPSIS:**

1. Normalise each system's column: $r_{mi} = u_{mi} / \sqrt{\sum_k u_{ki}^2}$
2. Weight each metric's row: $v_{mi} = w_m r_{mi}$
3. Take the best $v_i^+ = \max_m v_{mi}$ and worst $v_i^- = \min_m v_{mi}$ in each column
4. Distances: $D_m^\pm = \sqrt{\sum_i (v_{mi} - v_i^\pm)^2}$
5. Score: $T_m = D_m^- / (D_m^+ + D_m^-)$

## Reading the result

- NED has the highest weight, but ICP- ranks first because systems score much higher on it (mean utility 0.88, against 0.50 for NED).
- A rank combines a metric's weight with how well these systems score on it. It is not a measure of importance alone.
- CHM and CHD are nearly tied, so their order carries little meaning.
- SAW and TOPSIS normally rank options such as systems. Ranking metrics, with systems as columns, is a setup chosen for this analysis.

## Reproduce

```bash
uv run python scripts/cdq_metric_ranking.py
```

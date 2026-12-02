# CDQ ablation study

Full CDQ uses the six metrics for the 84 systems marked `yes` in [ms_results_review.csv](../metric_results/ms_results_review.csv). For each of the 41 subsets, refit CRITIC weights using min-max scaled utilities for the retained metrics on the same cohort. Score each system with the original utility functions and the refitted weights. Removed metrics have weight zero.

The full-CDQ reference uses the unrounded CRITIC weights (SM 0.0976, IFN 0.1815, ICP- 0.1649, NED 0.2493, CHD 0.1545, CHM 0.1522, rounded here). See the [weighting method](../cdq_weights/REPORT.md#formulation).

Mean full CDQ is **0.5908**. Mean CDQ− is the average subset score across the same systems. Error is CDQ− minus full CDQ. MAE measures average absolute score change, RMSE emphasizes larger changes, and Spearman measures ranking agreement. These are in-sample measures of agreement with full CDQ. Architectural quality would require an independent reference.

## Remove one metric

| Removed | Mean CDQ− | MAE | RMSE | Mean error | Max absolute error | Spearman |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SM | 0.5990 | 0.0199 | 0.0227 | +0.0082 | 0.0409 | 0.9894 |
| CHM | 0.5984 | 0.0227 | 0.0284 | +0.0076 | 0.0614 | 0.9660 |
| CHD | 0.6005 | 0.0246 | 0.0297 | +0.0097 | 0.0933 | 0.9555 |
| IFN | 0.5887 | 0.0326 | 0.0404 | -0.0021 | 0.0878 | 0.9388 |
| ICP- | 0.5330 | 0.0648 | 0.0723 | -0.0579 | 0.1340 | 0.9599 |
| NED | 0.6272 | 0.0872 | 0.1015 | +0.0364 | 0.2233 | 0.6759 |

## Remove two metrics

| Removed | Mean CDQ− | MAE | RMSE | Mean error | Max absolute error | Spearman |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SM, CHM | 0.6062 | 0.0369 | 0.0460 | +0.0154 | 0.0964 | 0.9498 |
| SM, CHD | 0.6081 | 0.0375 | 0.0478 | +0.0173 | 0.1350 | 0.9394 |
| SM, IFN | 0.5984 | 0.0455 | 0.0544 | +0.0076 | 0.1057 | 0.9175 |
| IFN, CHM | 0.5978 | 0.0497 | 0.0587 | +0.0070 | 0.1314 | 0.8917 |
| IFN, CHD | 0.6007 | 0.0518 | 0.0608 | +0.0099 | 0.1309 | 0.8754 |
| ICP-, CHD | 0.5393 | 0.0592 | 0.0701 | -0.0516 | 0.1529 | 0.9351 |
| ICP-, CHM | 0.5359 | 0.0628 | 0.0752 | -0.0549 | 0.2000 | 0.9406 |
| CHD, CHM | 0.6193 | 0.0680 | 0.0822 | +0.0285 | 0.1693 | 0.8339 |
| SM, ICP- | 0.5299 | 0.0735 | 0.0928 | -0.0609 | 0.1952 | 0.9275 |
| IFN, ICP- | 0.5137 | 0.0856 | 0.1081 | -0.0772 | 0.2377 | 0.8669 |
| NED, CHM | 0.6377 | 0.0873 | 0.1038 | +0.0469 | 0.2279 | 0.7058 |
| NED, CHD | 0.6410 | 0.0880 | 0.1077 | +0.0502 | 0.2598 | 0.6947 |
| IFN, NED | 0.6343 | 0.0933 | 0.1111 | +0.0434 | 0.2607 | 0.6368 |
| SM, NED | 0.6613 | 0.1030 | 0.1251 | +0.0704 | 0.2979 | 0.6797 |
| ICP-, NED | 0.5491 | 0.1088 | 0.1310 | -0.0417 | 0.2999 | 0.5731 |

## Remove three metrics

| Removed | Mean CDQ− | MAE | RMSE | Mean error | Max absolute error | Spearman |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SM, IFN, CHM | 0.6058 | 0.0628 | 0.0758 | +0.0150 | 0.1527 | 0.8753 |
| SM, IFN, CHD | 0.6081 | 0.0664 | 0.0789 | +0.0172 | 0.1649 | 0.8588 |
| ICP-, CHD, CHM | 0.5508 | 0.0759 | 0.0948 | -0.0400 | 0.2565 | 0.8416 |
| SM, ICP-, CHD | 0.5352 | 0.0811 | 0.0988 | -0.0557 | 0.2190 | 0.8937 |
| SM, ICP-, CHM | 0.5317 | 0.0834 | 0.1034 | -0.0591 | 0.2678 | 0.8964 |
| SM, CHD, CHM | 0.6277 | 0.0859 | 0.1070 | +0.0368 | 0.2148 | 0.8186 |
| IFN, ICP-, CHD | 0.5159 | 0.0910 | 0.1142 | -0.0750 | 0.2625 | 0.8260 |
| IFN, ICP-, CHM | 0.5102 | 0.0928 | 0.1212 | -0.0806 | 0.3015 | 0.8370 |
| IFN, NED, CHM | 0.6473 | 0.0948 | 0.1146 | +0.0564 | 0.2686 | 0.6451 |
| IFN, NED, CHD | 0.6525 | 0.0991 | 0.1218 | +0.0617 | 0.3496 | 0.6336 |
| NED, CHD, CHM | 0.6700 | 0.1042 | 0.1374 | +0.0792 | 0.3250 | 0.6361 |
| ICP-, NED, CHD | 0.5584 | 0.1046 | 0.1245 | -0.0325 | 0.2660 | 0.5776 |
| ICP-, NED, CHM | 0.5536 | 0.1065 | 0.1262 | -0.0372 | 0.2660 | 0.5926 |
| SM, NED, CHM | 0.6743 | 0.1084 | 0.1331 | +0.0834 | 0.2979 | 0.6982 |
| SM, IFN, ICP- | 0.5091 | 0.1101 | 0.1423 | -0.0817 | 0.3208 | 0.8233 |
| SM, NED, CHD | 0.6784 | 0.1103 | 0.1392 | +0.0876 | 0.3335 | 0.6874 |
| SM, IFN, NED | 0.6834 | 0.1194 | 0.1449 | +0.0926 | 0.3302 | 0.6493 |
| IFN, ICP-, NED | 0.5232 | 0.1263 | 0.1576 | -0.0676 | 0.3136 | 0.4672 |
| IFN, CHD, CHM | 0.6411 | 0.1379 | 0.1617 | +0.0503 | 0.4117 | 0.6357 |
| SM, ICP-, NED | 0.5595 | 0.1414 | 0.1632 | -0.0314 | 0.4043 | 0.5646 |

## How many metrics to keep

| Retained count | Best subset by MAE | Best MAE | Median subset MAE | Worst MAE | Spearman for best MAE subset |
| ---: | --- | ---: | ---: | ---: | ---: |
| 5 | IFN, ICP-, NED, CHD, CHM | 0.0199 | 0.0286 | 0.0872 | 0.9894 |
| 4 | IFN, ICP-, NED, CHD | 0.0369 | 0.0680 | 0.1088 | 0.9498 |
| 3 | ICP-, NED, CHD | 0.0628 | 0.1016 | 0.1414 | 0.8753 |

**Four metrics are the practical compromise for this cohort** if saving two metric calculations is worth a mean score change of 0.0369. Keep IFN, ICP-, NED, CHD. Moving from five to four raises the best MAE by 0.0170. Moving from four to three raises it by a further 0.0259 and drops Spearman from 0.9498 to 0.8753.

If ranking fidelity is the priority, drop only SM (Spearman 0.9894). With a hard limit of three metrics, IFN, NED, CHD gives the best rank agreement (Spearman 0.8964, MAE 0.0834), while ICP-, NED, CHD gives the lowest score error (MAE 0.0628).

All three lowest-MAE subsets retain NED and ICP-. Dropping NED alone changes both scores and rankings the most among single removals. The two best four-metric subsets differ only in which cohesion metric they keep: MAE is 0.0369 when keeping CHD and 0.0375 when keeping CHM. The gap of 0.0007 is negligible, so either CHD or CHM can be chosen. Dropping both cohesion metrics raises MAE to 0.0680 and lowers Spearman to 0.8339. The study uses metric count as the measure of simplification. Runtime savings were not measured.

[Subset weights and aggregate errors](subsets.csv) · [Per-system CDQ and errors](scores.csv)

Reproduce with `uv run python -m scripts.cdq_ablation` from the repository root.

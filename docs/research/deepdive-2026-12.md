# Research deep dive: predictive skill (generated)

Generated 2026-12-16. Script: `scripts/research_deepdive.py`.

## A. Live board vs baselines (outcome: realised next-7-day skiability)

368 dates (1980-12-01 .. 2026-03-15).

### All dates
| | mean_rho | delta_vs_model | ci95 | dates_better | dates_worse | n_dates |
|---|---|---|---|---|---|---|
| model | 0.673 | 0.0 | [0.0, 0.0] | 0 | 0 | 368 |
| base_only | 0.775 | 0.102 | [0.094, 0.11] | 341 | 27 | 368 |
| fresh_only | 0.121 | -0.552 | [-0.577, -0.528] | 3 | 365 | 368 |
| persistence | 0.898 | 0.225 | [0.215, 0.235] | 366 | 2 | 368 |
| model+persistence | 0.846 | 0.173 | [0.167, 0.179] | 368 | 0 | 368 |
| refit | 0.78 | 0.107 | [0.099, 0.115] | 353 | 15 | 368 |
| cand_small (b.28 f.14 s.10 q.14) | 0.721 | 0.048 | [0.045, 0.051] | 357 | 11 | 368 |
| cand_mid (b.34 f.10 s.08 q.14) | 0.747 | 0.074 | [0.069, 0.079] | 354 | 14 | 368 |
| cand_big (b.40 f.08 s.06 q.12) | 0.761 | 0.088 | [0.083, 0.094] | 356 | 12 | 368 |

### Train seasons (<= 2021)
| | mean_rho | delta_vs_model | ci95 | dates_better | dates_worse | n_dates |
|---|---|---|---|---|---|---|
| model | 0.674 | 0.0 | [0.0, 0.0] | 0 | 0 | 336 |
| base_only | 0.775 | 0.101 | [0.093, 0.11] | 311 | 25 | 336 |
| fresh_only | 0.125 | -0.55 | [-0.575, -0.524] | 3 | 333 | 336 |
| persistence | 0.899 | 0.224 | [0.214, 0.235] | 335 | 1 | 336 |
| model+persistence | 0.847 | 0.173 | [0.166, 0.179] | 336 | 0 | 336 |
| refit | 0.78 | 0.106 | [0.098, 0.113] | 322 | 14 | 336 |
| cand_small (b.28 f.14 s.10 q.14) | 0.722 | 0.047 | [0.044, 0.05] | 326 | 10 | 336 |
| cand_mid (b.34 f.10 s.08 q.14) | 0.747 | 0.073 | [0.067, 0.078] | 323 | 13 | 336 |
| cand_big (b.40 f.08 s.06 q.12) | 0.761 | 0.087 | [0.081, 0.093] | 325 | 11 | 336 |

### Test seasons (> 2021)
| | mean_rho | delta_vs_model | ci95 | dates_better | dates_worse | n_dates |
|---|---|---|---|---|---|---|
| model | 0.659 | 0.0 | [0.0, 0.0] | 0 | 0 | 32 |
| base_only | 0.775 | 0.116 | [0.088, 0.146] | 30 | 2 | 32 |
| fresh_only | 0.08 | -0.579 | [-0.658, -0.5] | 0 | 32 | 32 |
| persistence | 0.887 | 0.229 | [0.193, 0.264] | 31 | 1 | 32 |
| model+persistence | 0.831 | 0.172 | [0.149, 0.195] | 32 | 0 | 32 |
| refit | 0.781 | 0.122 | [0.095, 0.15] | 31 | 1 | 32 |
| cand_small (b.28 f.14 s.10 q.14) | 0.717 | 0.058 | [0.044, 0.073] | 31 | 1 | 32 |
| cand_mid (b.34 f.10 s.08 q.14) | 0.746 | 0.087 | [0.067, 0.109] | 31 | 1 | 32 |
| cand_big (b.40 f.08 s.06 q.12) | 0.76 | 0.101 | [0.078, 0.126] | 31 | 1 | 32 |

### Mean rho by month
| | model | base_only | fresh_only | persistence | model+persistence | refit | cand_small (b.28 f.14 s.10 q.14) | cand_mid (b.34 f.10 s.08 q.14) | cand_big (b.40 f.08 s.06 q.12) |
|---|---|---|---|---|---|---|---|---|---|
| 12 | 0.667 | 0.773 | 0.14 | 0.864 | 0.824 | 0.776 | 0.715 | 0.742 | 0.757 |
| 1 | 0.671 | 0.79 | 0.091 | 0.921 | 0.858 | 0.794 | 0.726 | 0.755 | 0.772 |
| 2 | 0.667 | 0.776 | 0.112 | 0.912 | 0.855 | 0.781 | 0.717 | 0.744 | 0.759 |
| 3 | 0.687 | 0.763 | 0.139 | 0.893 | 0.846 | 0.769 | 0.727 | 0.747 | 0.756 |

### Pooled within-region rho
| | n | model | base_only | persistence | cand_small (b.28 f.14 s.10 q.14) | cand_mid (b.34 f.10 s.08 q.14) | cand_big (b.40 f.08 s.06 q.12) |
|---|---|---|---|---|---|---|---|
| Southern Europe | 9263 | 0.645 | 0.667 | 0.883 | 0.678 | 0.691 | 0.695 |
| Pacific Northwest | 2013 | 0.375 | 0.625 | 0.804 | 0.434 | 0.471 | 0.504 |
| Colorado | 3262 | 0.362 | 0.562 | 0.933 | 0.435 | 0.481 | 0.506 |
| Northern Europe | 1985 | 0.486 | 0.653 | 0.919 | 0.546 | 0.583 | 0.604 |
| British Columbia | 1899 | 0.765 | 0.798 | 0.934 | 0.786 | 0.796 | 0.8 |
| Eastern Canada | 755 | 0.541 | 0.609 | 0.854 | 0.576 | 0.59 | 0.593 |
| New Zealand | 371 | 0.691 | 0.864 | 0.89 | 0.764 | 0.797 | 0.811 |
| Japan | 1395 | 0.472 | 0.523 | 0.91 | 0.498 | 0.507 | 0.514 |
| Northern Rockies | 2160 | 0.474 | 0.719 | 0.913 | 0.541 | 0.58 | 0.611 |
| Tahoe & Sierra | 1852 | 0.559 | 0.682 | 0.834 | 0.602 | 0.623 | 0.638 |
| Alberta | 1594 | 0.477 | 0.456 | 0.933 | 0.48 | 0.479 | 0.477 |
| South America | 178 | 0.816 | 0.955 | 0.955 | 0.88 | 0.909 | 0.919 |
| Northeast | 1957 | 0.268 | 0.614 | 0.725 | 0.326 | 0.378 | 0.417 |
| Utah | 1987 | 0.406 | 0.579 | 0.882 | 0.484 | 0.535 | 0.565 |

### Board top-10 that are also top-10 for fresh snow (share)
| | overlap |
|---|---|
| model | 0.304 |
| base_only | 0.242 |
| cand_small (b.28 f.14 s.10 q.14) | 0.275 |
| cand_mid (b.34 f.10 s.08 q.14) | 0.247 |
| cand_big (b.40 f.08 s.06 q.12) | 0.238 |
| refit | 0.225 |

Refit condition weights (train rho 0.78): `{'base': 0.5814, 'fresh': 0.0256, 'season': 0.0276, 'quality': 0.0254}`  
Current: `{'base': 0.2168, 'fresh': 0.1899, 'season': 0.1085, 'quality': 0.1448}`

## B. Forecast

40364 scorable rows, 2026-07-17 .. 2026-12-15.

### Calibration by provider x horizon
| | n | mtns | sum_pred | sum_actual | actual_over_pred | mae | mae_zero | rank_corr |
|---|---|---|---|---|---|---|---|---|
| NWS 24h | 1538 | 46 | 573.5 | 646.4 | 1.13 | 0.405 | 0.42 | 0.58 |
| NWS 4-10d | 473 | 37 | 1350.8 | 3286.7 | 2.43 | 5.69 | 6.949 | 0.574 |
| NWS 48h | 1269 | 46 | 741.2 | 1155.9 | 1.56 | 0.73 | 0.911 | 0.632 |
| NWS 72h | 1145 | 46 | 799.1 | 1587.9 | 1.99 | 1.083 | 1.387 | 0.617 |
| Open-Meteo 24h | 9177 | 65 | 1566.2 | 3034.8 | 1.94 | 0.293 | 0.331 | 0.595 |
| Open-Meteo 4-10d | 8662 | 64 | 13401.0 | 27621.9 | 2.06 | 2.298 | 3.189 | 0.682 |
| Open-Meteo 48h | 9092 | 65 | 2240.4 | 5997.7 | 2.68 | 0.536 | 0.66 | 0.6 |
| Open-Meteo 72h | 9008 | 65 | 2551.3 | 8953.0 | 3.51 | 0.823 | 0.994 | 0.558 |

### 72h calibration by region
| | n | sum_pred | sum_actual | actual_over_pred | rank_corr |
|---|---|---|---|---|---|
| Alberta | 595 | 115.8 | 259.0 | 2.24 | 0.531 |
| Australia | 735 | 16.9 | 863.9 | 51.16 | 0.38 |
| British Columbia | 300 | 20.5 | 133.2 | 6.49 | 0.508 |
| Colorado | 124 | 190.3 | 330.0 | 1.73 | 0.15 |
| Eastern Canada | 323 | 0.8 | 37.6 | 46.63 | 0.192 |
| Japan | 444 | 63.7 | 356.6 | 5.6 | 0.497 |
| New Zealand | 882 | 502.3 | 1984.7 | 3.95 | 0.506 |
| Northeast | 635 | 34.8 | 27.2 | 0.78 | 0.421 |
| Northern Europe | 879 | 138.4 | 208.2 | 1.5 | 0.757 |
| Northern Rockies | 88 | 127.6 | 274.7 | 2.15 | 0.538 |
| Pacific Northwest | 82 | 210.5 | 342.0 | 1.62 | 0.387 |
| South America | 735 | 997.7 | 3216.3 | 3.22 | 0.525 |
| Southern Europe | 4115 | 695.3 | 1893.5 | 2.72 | 0.529 |
| Tahoe & Sierra | 120 | 9.7 | 139.0 | 14.33 | 0.356 |
| Utah | 96 | 226.1 | 475.0 | 2.1 | 0.585 |

### Storm alert rules, 24h (191 real storms in 10715 rows)
| | alerts | storm_followed | at_least_half_floor | storms_caught |
|---|---|---|---|---|
| current (>= floor, pct >= 90) | 25 | 0.52 | 0.92 | 0.07 |
| >= 1.25x floor, pct >= 90 | 25 | 0.52 | 0.92 | 0.07 |
| >= 1.5x floor, pct >= 90 | 24 | 0.54 | 0.92 | 0.07 |
| >= floor, pct >= 95 | 15 | 0.53 | 1.0 | 0.04 |

### Storm alert rules, 72h (250 real storms in 10153 rows)
| | alerts | storm_followed | at_least_half_floor | storms_caught |
|---|---|---|---|---|
| current (>= floor, pct >= 90) | 27 | 0.7 | 0.85 | 0.08 |
| >= 1.25x floor, pct >= 90 | 24 | 0.71 | 0.88 | 0.07 |
| >= 1.5x floor, pct >= 90 | 15 | 0.93 | 0.93 | 0.06 |
| >= floor, pct >= 95 | 14 | 0.93 | 0.93 | 0.05 |

### What fell, by forecast high, 24h
| | n | mean_pred | mean_actual | share_actual_ge_2in | share_actual_ge_6in |
|---|---|---|---|---|---|
| <=32F | 1309 | 1.08 | 0.99 | 0.17 | 0.04 |
| 32-35F | 640 | 0.91 | 1.1 | 0.166 | 0.056 |
| 35-38F | 732 | 0.2 | 1.07 | 0.153 | 0.042 |
| 38-41F | 678 | 0.0 | 0.74 | 0.102 | 0.035 |
| >41F | 7356 | 0.0 | 0.06 | 0.007 | 0.002 |

### What fell, by forecast high, 72h
| | n | mean_pred | mean_actual | share_actual_ge_2in | share_actual_ge_6in |
|---|---|---|---|---|---|
| <=32F | 662 | 2.72 | 2.7 | 0.39 | 0.124 |
| 32-35F | 517 | 2.11 | 3.05 | 0.437 | 0.147 |
| 35-38F | 616 | 0.74 | 3.77 | 0.459 | 0.203 |
| 38-41F | 664 | 0.0 | 2.98 | 0.36 | 0.164 |
| >41F | 7694 | 0.0 | 0.37 | 0.045 | 0.015 |

### What fell, by forecast high, NWS 24h
| | n | mean_pred | mean_actual | share_actual_ge_2in | share_actual_ge_6in |
|---|---|---|---|---|---|
| <=32F | 375 | 1.27 | 1.01 | 0.213 | 0.056 |
| 32-35F | 113 | 0.74 | 1.07 | 0.212 | 0.071 |
| 35-38F | 98 | 0.15 | 0.72 | 0.122 | 0.041 |
| 38-41F | 79 | 0.0 | 0.33 | 0.076 | 0.013 |
| >41F | 873 | 0.0 | 0.06 | 0.008 | 0.003 |

### What fell, by forecast high, Open-Meteo 24h
| | n | mean_pred | mean_actual | share_actual_ge_2in | share_actual_ge_6in |
|---|---|---|---|---|---|
| <=32F | 934 | 1.0 | 0.98 | 0.153 | 0.033 |
| 32-35F | 527 | 0.95 | 1.11 | 0.156 | 0.053 |
| 35-38F | 634 | 0.2 | 1.12 | 0.158 | 0.043 |
| 38-41F | 599 | 0.0 | 0.79 | 0.105 | 0.038 |
| >41F | 6483 | 0.0 | 0.05 | 0.007 | 0.002 |

### What fell, by forecast high, NWS 72h
| | n | mean_pred | mean_actual | share_actual_ge_2in | share_actual_ge_6in |
|---|---|---|---|---|---|
| <=32F | 172 | 2.96 | 2.97 | 0.512 | 0.169 |
| 32-35F | 115 | 2.16 | 3.22 | 0.548 | 0.209 |
| 35-38F | 91 | 0.46 | 3.16 | 0.429 | 0.231 |
| 38-41F | 72 | 0.0 | 2.56 | 0.375 | 0.167 |
| >41F | 695 | 0.0 | 0.34 | 0.042 | 0.019 |

### What fell, by forecast high, Open-Meteo 72h
| | n | mean_pred | mean_actual | share_actual_ge_2in | share_actual_ge_6in |
|---|---|---|---|---|---|
| <=32F | 490 | 2.64 | 2.61 | 0.347 | 0.108 |
| 32-35F | 402 | 2.1 | 3.01 | 0.405 | 0.129 |
| 35-38F | 525 | 0.79 | 3.87 | 0.465 | 0.198 |
| 38-41F | 592 | 0.0 | 3.03 | 0.358 | 0.164 |
| >41F | 6999 | 0.0 | 0.38 | 0.045 | 0.015 |

### Bias correction, fit before 2026-10-01, scored after
| | multiplier | test_mae_raw | test_mae_corrected | test_sum_ratio_raw | test_sum_ratio_corrected |
|---|---|---|---|---|---|
| Open-Meteo 24h | 2.08 | 0.291 | 0.419 | 1.79 | 0.86 |
| Open-Meteo 4-10d | 2.04 | 2.213 | 2.516 | 2.09 | 1.03 |
| Open-Meteo 48h | 2.93 | 0.502 | 0.826 | 2.41 | 0.82 |
| Open-Meteo 72h | 4.08 | 0.733 | 1.388 | 2.98 | 0.73 |

\# Baseline model results (validation: 2026-12-07 to 2026-12-21)



Train rows: 1789 | Validation rows: 336. Time-based split, last 14 days held out.



\## RMSE (lower is better)



| metric | naive\_24h | random\_forest | ridge |

|---|---|---|---|

| aqi | 23.231 | 20.988 | 19.790 |

| humidity | 12.021 | 11.080 | 12.383 |

| precip\_mm | 0.187 | 0.270 | 0.282 |

| rain\_prob | 27.702 | 22.775 | 25.851 |

| temp\_c | 1.716 | 2.012 | 1.836 |

| uv\_index | 0.552 | 0.546 | 0.563 |

| wind\_cos | 0.630 | 0.457 | 0.500 |

| wind\_sin | 0.892 | 0.715 | 0.652 |

| wind\_speed\_ms | 1.129 | 0.807 | 0.943 |



\## R2 (higher is better)



| metric | naive\_24h | random\_forest | ridge |

|---|---|---|---|

| aqi | -0.904 | -0.554 | -0.382 |

| humidity | 0.265 | 0.375 | 0.220 |

| precip\_mm | -1.072 | -3.317 | -3.730 |

| rain\_prob | -1.074 | -0.402 | -0.806 |

| temp\_c | 0.703 | 0.592 | 0.660 |

| uv\_index | 0.764 | 0.768 | 0.754 |

| wind\_cos | -0.895 | 0.001 | -0.191 |

| wind\_sin | -1.128 | -0.368 | -0.136 |

| wind\_speed\_ms | -0.752 | 0.105 | -0.222 |



\## Notes

\- Models beat the naive baseline on 7 of 9 targets (wind targets by a clear margin).

\- Naive baseline wins on precip\_mm and temp\_c.

\- precip\_mm is mostly zeros, so every model has a negative R2 there.


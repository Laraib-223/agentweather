\# Model comparison (validation: last 14 days, same split for every model)



Models: naive 24 h baseline, Ridge, Random Forest, LSTM (all trained in one run by src/training/train\_all.py) and SARIMAX. SARIMAX is slow, so it is scored only on every 6th validation hour; the full per-subset numbers are in model\_comparison.csv.



\## RMSE on all validation hours (lower is better)



| metric | lstm | naive\_24h | random\_forest | ridge |

|---|---|---|---|---|

| aqi | 21.113 | 24.447 | 21.318 | 19.169 |

| humidity | 9.263 | 10.990 | 9.563 | 10.353 |

| precip\_mm | 0.229 | 0.168 | 0.343 | 0.280 |

| rain\_prob | 17.611 | 24.530 | 18.738 | 20.969 |

| temp\_c | 2.161 | 1.514 | 1.520 | 1.947 |

| uv\_index | 0.488 | 0.461 | 0.454 | 0.475 |

| wind\_cos | 0.427 | 0.612 | 0.438 | 0.448 |

| wind\_sin | 0.723 | 0.859 | 0.622 | 0.633 |

| wind\_speed\_ms | 0.970 | 1.168 | 0.779 | 0.941 |



\## R2 on all validation hours (higher is better)



| metric | lstm | naive\_24h | random\_forest | ridge |

|---|---|---|---|---|

| aqi | -0.621 | -1.173 | -0.652 | -0.336 |

| humidity | 0.560 | 0.380 | 0.531 | 0.450 |

| precip\_mm | -4.793 | -2.099 | -11.971 | -7.635 |

| rain\_prob | -0.380 | -1.676 | -0.562 | -0.956 |

| temp\_c | 0.556 | 0.782 | 0.781 | 0.640 |

| uv\_index | 0.823 | 0.842 | 0.847 | 0.833 |

| wind\_cos | 0.041 | -0.973 | -0.011 | -0.056 |

| wind\_sin | -0.633 | -1.306 | -0.210 | -0.250 |

| wind\_speed\_ms | -0.339 | -0.940 | 0.137 | -0.259 |



\## Findings

\- Clear wins over the naive baseline: aqi (Ridge), rain\_prob (LSTM), humidity (LSTM), wind\_speed\_ms, wind\_sin (Random Forest), wind\_cos (LSTM).

\- Ties: temp\_c and uv\_index (daily cycles are strong, so yesterday's value is already close).

\- precip\_mm: the naive baseline wins; rain is rare and every model has a strongly negative R2.

\- Winners were first selected on 56 common points, which is noisy; selection was then switched to all validation hours.


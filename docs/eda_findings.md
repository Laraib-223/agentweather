\# EDA findings (90 days of hourly data, Rawalpindi)



Source: Open-Meteo history, 2,173 hourly rows. Figures are in docs/figures.



| metric | mean | min | max | note |

|---|---|---|---|---|

| aqi | 119.7 | 66 | 195 | Never in the "good" range during this period |

| temp\_c | 18.1 | 3.9 | 32.6 | Seasonal drop from October into winter |

| precip\_mm | 0.06 | 0 | 10.6 | Zero in at least 75% of hours |

| rain\_prob | 7.5 | 0 | 100 | Median 0, heavily skewed |

| humidity | 68.1 | 31 | 98 | |

| uv\_index | 1.16 | 0 | 6.8 | Zero at night (median 0) |

| wind\_speed\_ms | 1.28 | 0 | 5.83 | Calm on average |

| wind\_dir\_deg | 197.7 | 2 | 360 | Median 253, upper quartile 297 (west to north-west) |



\## Observations

\- No missing values in the historical download; imputation is exercised by the live collector, where gaps occur.

\- Precipitation and rain probability are zero-inflated, which makes them hard to forecast (negative R2 for most models).

\- Wind direction is circular, so it is modelled as sin and cos.



\## From the figures (add after viewing)

\- AQI daily pattern:

\- Temperature daily pattern:

\- Autocorrelation at lag 24 h:


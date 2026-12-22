\# SARIMAX results (validation: 2026-12-07 to 2026-12-21)



SARIMAX(1,0,1)(1,0,1,24) fitted per metric on training data only. Evaluated on 52 forecast origins (every 6 hours), each predicting 24 hours ahead. The naive column is scored on the same 52 points, so it differs slightly from the baseline table in baseline\_results.md.



\## RMSE (lower is better)



| metric | naive\_same\_points | sarimax |

|---|---|---|

| aqi | 24.156 | 25.843 |

| humidity | 12.478 | 10.516 |

| precip\_mm | 0.202 | 0.143 |

| rain\_prob | 28.743 | 22.871 |

| temp\_c | 1.867 | 1.635 |

| uv\_index | 0.664 | 0.458 |

| wind\_cos | 0.588 | 0.431 |

| wind\_sin | 0.895 | 0.733 |

| wind\_speed\_ms | 1.201 | 0.915 |



\## R2 (higher is better)



| metric | naive\_same\_points | sarimax |

|---|---|---|

| aqi | -1.106 | -1.410 |

| humidity | 0.182 | 0.419 |

| precip\_mm | -1.074 | -0.037 |

| rain\_prob | -1.150 | -0.361 |

| temp\_c | 0.646 | 0.729 |

| uv\_index | 0.773 | 0.892 |

| wind\_cos | -1.085 | -0.120 |

| wind\_sin | -1.135 | -0.431 |

| wind\_speed\_ms | -0.734 | -0.005 |



\## Notes

\- SARIMAX beats the naive baseline on 8 of 9 targets; naive wins on AQI.

\- Only 52 forecast points, so R2 values are noisy.


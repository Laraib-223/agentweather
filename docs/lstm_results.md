\# LSTM results



PyTorch LSTM (1 layer, 64 units, 48-hour input window, 30 epochs, Adam, multi-output for all 9 targets). Time-based split: the last 14 days are validation. Inputs and targets are standardised using training rows only.



Final epoch: train loss 0.190, validation loss 0.693 (the gap shows overfitting on a small dataset).



\## RMSE (lower is better)



| metric | lstm | naive\_24h |

|---|---|---|

| aqi | 20.222 | 24.096 |

| humidity | 10.959 | 12.421 |

| precip\_mm | 0.262 | 0.194 |

| rain\_prob | 24.542 | 28.748 |

| temp\_c | 2.483 | 1.770 |

| uv\_index | 0.560 | 0.571 |

| wind\_cos | 0.448 | 0.644 |

| wind\_sin | 0.761 | 0.924 |

| wind\_speed\_ms | 0.987 | 1.168 |



\## R2 (higher is better)



| metric | lstm | naive\_24h |

|---|---|---|

| aqi | -0.418 | -1.013 |

| humidity | 0.379 | 0.203 |

| precip\_mm | -2.804 | -1.078 |

| rain\_prob | -0.539 | -1.112 |

| temp\_c | 0.358 | 0.673 |

| uv\_index | 0.754 | 0.744 |

| wind\_cos | 0.027 | -1.010 |

| wind\_sin | -0.472 | -1.169 |

| wind\_speed\_ms | -0.305 | -0.829 |



\## Notes

\- Beats the naive baseline on 7 of 9 targets; loses on temp\_c and precip\_mm.

\- The naive column differs slightly from baseline\_results.md because each workflow re-downloads fresh history, which shifts the validation window by a few hours.


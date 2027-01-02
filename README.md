# AgentWeather

AgentWeather forecasts the next 24 hours of weather and air quality for Rawalpindi: AQI, temperature, rain (amount and chance), humidity, UV index and wind (speed and direction). A few small agents write alerts and a weather report from the forecasts and keep an eye on whether the models are going stale.

Live dashboard: https://agentweather-bkdeztzov7wiph2vjavdca.streamlit.app

## Architecture

```mermaid
flowchart TD
A["OpenWeather and Open-Meteo APIs"] -->|"every hour, GitHub Actions"| B["Fuse sources, impute gaps, build features"]
B --> C["Hopsworks Feature Store"]
C --> D["Nightly training: naive, Ridge, Random Forest, SARIMAX, LSTM"]
D --> E["Hopsworks Model Registry"]
E --> F["Forecast Agent"]
F --> G["Alert Agent"]
G --> H["Weather Report Agent, daily or on a new alert"]
H --> I["Drift Agent"]
I -->|"drift found"| J["GitHub Issue and extra training run"]
J --> D
F --> K["Forecast Ledger"]
G --> L["Alert log"]
H --> M["Report log"]
I --> N["Drift log"]
G --> O["LLM call log and failure log"]
K --> P["Streamlit dashboard"]
L --> P
M --> P
N --> P
O --> P
```

## How it works

Every hour a GitHub Action pulls current data from OpenWeather and Open-Meteo, fuses it into one row per hour and stores it in the Hopsworks Feature Store. For training I downloaded 90 days of hourly history from Open-Meteo and built features from it (time features, rolling averages, lags). The target for each row is the value 24 hours later.

Each night a workflow trains five things on the same time-based split (the last 14 days are held out): a naive baseline that just repeats the value from 24 hours ago, Ridge, Random Forest, SARIMAX and an LSTM. The best of Ridge, Random Forest and LSTM for each metric goes into the Hopsworks Model Registry, and a new model only replaces the old one if its validation error is lower.

Every hour the agent graph (LangGraph) then runs four steps:

1. Forecast: load the registered models and forecast the next 24 hours. Every forecast is written to a ledger.
2. Alert: fixed rules decide whether anything is hazardous. Gemini only writes the wording, for the public, sensitive groups and outdoor workers.
3. Report: writes a news-style report once a day, and again if the set of alerts changes.
4. Drift: compares the last week of data with the training data and the recent forecast error with the validation error. If something drifts it logs it, opens a GitHub Issue and triggers a training run.

If one Gemini model fails, the next one is tried, and if all fail a plain template is used. Every call is logged with its prompt, response, latency and status.

## Model results

RMSE on the 14 held-out days, all hours. Lower is better. "Naive" repeats the value from 24 hours earlier. These numbers are from the nightly run of 23 December 2026; later runs differ slightly because the validation window moves.

| Metric | Naive | Ridge | Random Forest | LSTM | Best |
|---|---|---|---|---|---|
| AQI | 24.447 | 19.169 | 21.318 | 21.113 | Ridge |
| Temperature (C) | 1.514 | 1.947 | 1.520 | 2.161 | Naive / Random Forest |
| Rain amount (mm/h) | 0.168 | 0.280 | 0.343 | 0.229 | Naive |
| Rain probability (%) | 24.530 | 20.969 | 18.738 | 17.611 | LSTM |
| Humidity (%) | 10.990 | 10.353 | 9.563 | 9.263 | LSTM |
| UV index | 0.461 | 0.475 | 0.454 | 0.488 | Random Forest (tie) |
| Wind speed (m/s) | 1.168 | 0.941 | 0.779 | 0.970 | Random Forest |
| Wind direction, sin | 0.859 | 0.633 | 0.622 | 0.723 | Random Forest |
| Wind direction, cos | 0.612 | 0.448 | 0.438 | 0.427 | LSTM |

SARIMAX is slow, so it was scored separately on every sixth validation hour (52 forecasts), against the naive baseline on the same points:

| Metric | Naive | SARIMAX |
|---|---|---|
| AQI | 24.156 | 25.843 |
| Temperature (C) | 1.867 | 1.635 |
| Rain amount (mm/h) | 0.202 | 0.143 |
| Rain probability (%) | 28.743 | 22.871 |
| Humidity (%) | 12.478 | 10.516 |
| UV index | 0.664 | 0.458 |
| Wind speed (m/s) | 1.201 | 0.915 |
| Wind direction, sin | 0.895 | 0.733 |
| Wind direction, cos | 0.588 | 0.431 |

The models beat the naive baseline for AQI, humidity, rain probability and the wind values. Temperature and UV are about a tie, because yesterday's value is already a good guess for a daily cycle. Rain amount is the weak spot: no model beat the current value, so the forecast uses it. Full results are in docs/final_comparison.md, docs/sarimax_results.md and on the dashboard.

## If an API key fails

If the Gemini key is missing, wrong or out of quota, each call tries three models and then falls back to a fixed template. Hazards are decided by fixed rules, so alerts and reports still appear; they are marked as written by the template in the logs. The dashboard needs no key, because it reads files committed to the repository. If the Hopsworks or OpenWeather key fails, that hourly run fails and the next hour tries again, and the dashboard keeps showing the last good forecast.

## Things that went wrong

The full list is in docs/issues_log.md. The main ones:

- AQICN had no usable station for Rawalpindi or Islamabad through its API, so air quality comes from OpenWeather and Open-Meteo instead.
- My laptop blocks some compiled libraries (the Hopsworks client, scikit-learn, PyTorch), so training and the agents run on GitHub Actions and not locally.
- GitHub often skips or delays hourly scheduled runs, so the live collector has gaps. The 90-day backfill is what the models actually train on.
- A column type mismatch broke the Hopsworks upload once, so every numeric column is now cast to float.
- Data drift stays high because the data moves from autumn into winter, and retraining on the same rolling window cannot fix that.

## Running it

Add three secrets in the repository settings under Secrets and variables, then Actions. Their names are listed in the file .env.example. Then start these from the Actions tab, in this order: Backfill features, Daily training, Forecast agent. The dashboard is deployed on Streamlit Community Cloud from dashboard/app.py.

## Where things are

- src/ingestion and src/features: collecting data and building features
- src/training: models, comparison and registry
- src/agents: the four agents and the LLM fallback chain
- src/monitoring: ledger, LLM call log, log export
- src/explain: SHAP and LIME
- dashboard: the Streamlit app
- state: latest agent output and log exports, committed by the workflow
- docs: report, results, figures and the issues log

## Limitations

There are only about 90 days of data, so several R2 values are negative, especially for AQI and rain. The last alert that the agents remember is kept in a small file in the state folder and not in the ledger. The drift score does not work well for rain because it is mostly zeros.

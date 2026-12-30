# AgentWeather

AgentWeather forecasts the next 24 hours of weather and air quality for Rawalpindi: AQI, temperature, rain (amount and chance), humidity, UV index and wind (speed and direction). A few small agents write alerts and a weather report from the forecasts and keep an eye on whether the models are going stale.

Live dashboard: https://agentweather-bkdeztzov7wiph2vjavdca.streamlit.app

## Overview

1. Every hour a GitHub Action collects current data from OpenWeather and Open-Meteo and stores it in the Hopsworks Feature Store.
2. Every night a workflow trains the models and registers the best one for each metric in the Hopsworks Model Registry.
3. Every hour an agent graph forecasts the next 24 hours, writes alerts, writes a report when needed and checks for drift.
4. A Streamlit dashboard shows the forecasts, the report, the agent activity, the explanations and the drift results.

## How it works

Every hour a GitHub Action pulls current data from OpenWeather and Open-Meteo, fuses it into one row per hour and stores it in the Hopsworks Feature Store. For training I downloaded 90 days of hourly history from Open-Meteo and built features from it (time features, rolling averages, lags). The target for each row is the value 24 hours later.

Each night a workflow trains five things on the same time-based split (the last 14 days are held out): a naive baseline that just repeats the value from 24 hours ago, Ridge, Random Forest, SARIMAX and an LSTM. The best of Ridge, Random Forest and LSTM for each metric goes into the Hopsworks Model Registry, and a new model only replaces the old one if its validation error is lower.

Every hour the agent graph (LangGraph) then runs four steps:

1. Forecast: load the registered models and forecast the next 24 hours. Every forecast is written to a ledger.
2. Alert: fixed rules decide whether anything is hazardous. Gemini only writes the wording, for the public, sensitive groups and outdoor workers.
3. Report: writes a news-style report once a day, and again if the set of alerts changes.
4. Drift: compares the last week of data with the training data and the recent forecast error with the validation error. If something drifts it logs it, opens a GitHub Issue and triggers a training run.

If one Gemini model fails, the next one is tried, and if all fail a plain template is used. Every call is logged with its prompt, response, latency and status.

## Results in short

The models beat the naive baseline for AQI, humidity, rain probability and the three wind values. Temperature and UV are about a tie, because yesterday's value is already a good guess for a daily cycle. Rain amount is the weak spot: nothing beat the current value, so that is what the forecast uses. The full tables are in docs/final_comparison.md and on the dashboard.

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
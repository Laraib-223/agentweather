\# AgentWeather



Automated 24-hour forecasting of six weather and air-quality metrics for \*\*Rawalpindi, Pakistan\*\*, with a LangGraph agent layer that writes alerts and a news-style weather report and watches for data and model drift.



\*\*Live dashboard:\*\* https://agentweather-bkdeztzov7wiph2vjavdca.streamlit.app



Metrics forecast 24 hours ahead: AQI, temperature, precipitation (mm and rain probability), humidity, UV index, wind (speed and direction).



\## How it works



```

OpenWeather + Open-Meteo APIs

&#x20;       |  (hourly, GitHub Actions)

&#x20;       v

&#x20;fuse + impute + features ----> Hopsworks Feature Store (raw\_observations, weather\_features)

&#x20;       |

&#x20;       v

&#x20;daily training (naive, Ridge, Random Forest, SARIMAX, LSTM) ----> Hopsworks Model Registry

&#x20;       |

&#x20;       v

&#x20;LangGraph graph (hourly):  Forecast -> Alert -> (Report if new alert or daily) -> Drift

&#x20;       |                       |          |                                        |

&#x20;       v                       v          v                                        v

&#x20;forecast\_ledger          alert\_log   report\_log                    drift\_log + GitHub Issue

&#x20;agent\_call\_log + failure\_log (every LLM call)                       + retrain trigger

&#x20;       |

&#x20;       v

&#x20;state/ and docs/ files ----> Streamlit dashboard

```



\## Data sources



\- \*\*OpenWeather\*\* (current weather and air pollution): live hourly collector.

\- \*\*Open-Meteo\*\* (weather, UV, rain probability, air quality, history): live collector and the 90-day backfill used for training.

\- \*\*AQICN\*\* was tried first, but its API returned no usable station for Rawalpindi or Islamabad (see `docs/issues\_log.md`).

\- Fusion: every source keeps its own columns, and fused columns are added (mean for temperature, humidity, wind speed and PM; circular mean for wind direction).



\## Imputation



Gaps of 1 to 3 hours are interpolated, longer gaps copy the value from 24 hours earlier, and anything left is forward-filled for up to 6 hours. Every imputed row is flagged (`was\_imputed`, `n\_imputed`). The rule is in `src/features/build\_features.py` and is checked by a self-test.



\## Models



For every target the models are compared with a naive baseline (the value from 24 hours ago) on a time-based split (last 14 days held out, never shuffled):



| Family | Model |

|---|---|

| Baseline | Value from 24 h ago |

| Statistical | SARIMAX (1,0,1)(1,0,1,24) |

| Classical ML | Ridge, Random Forest |

| Deep learning | LSTM (PyTorch, 48 h window, multi-output) |



Results are in `docs/final\_comparison.md`, `docs/model\_comparison.csv` and on the dashboard's Models tab. The best Ridge, Random Forest or LSTM model per metric goes to the Hopsworks Model Registry, and a new model replaces the registered one only if its validation RMSE is lower (`src/training/registry.py`). Rain amount uses the current value, because no trained model beat it.



\## Agents (LangGraph, `src/agents/`)



| Agent | Job |

|---|---|

| Forecast | Loads the registered models, forecasts 24 h ahead, logs every forecast to the Forecast Ledger |

| Alert | Fixed rules decide hazards for all metrics; Gemini writes text for the public, sensitive groups and outdoor workers |

| Weather Report | Writes one news-style report daily and when the set of alerts changes |

| Drift | Data drift (PSI of the last 7 days against training data) and model drift (recent RMSE against validation RMSE); logs events, opens a GitHub Issue and triggers a training run |



LLM calls try `gemini-flash-lite-latest`, then `gemini-3-flash-preview`, then `gemini-3.1-flash-lite-preview`, and finally a rule-based template. Every attempt (prompt, response, latency, status) goes to `agent\_call\_log`, and failures also go to `failure\_log`.



\## Logs (Hopsworks Feature Store)



`forecast\_ledger`, `agent\_call\_log`, `failure\_log`, `alert\_log`, `report\_log`, `drift\_log`. Recent copies are exported to `state/` for the dashboard.



\## GitHub Actions (`.github/workflows/`)



| Workflow | Trigger | Purpose |

|---|---|---|

| `hourly\_pipeline.yml` | hourly | Fetch, fuse and upload raw observations |

| `forecast.yml` | hourly | Run the agent graph, export logs, commit `state/` |

| `daily\_train.yml` | daily, manual, or `drift-detected` dispatch | Train and compare all models, register the best |

| `backfill.yml` | manual | Download 90 days of history, build features, upload |

| `eda.yml`, `explain.yml` | manual | EDA figures; SHAP and LIME figures |

| `train\_baselines.yml`, `train\_sarimax.yml`, `train\_lstm.yml` | manual | Per-family training runs |



GitHub may start scheduled runs several minutes late, and on quiet repositories it skips some.



\## Secrets (GitHub, Settings, Secrets and variables, Actions)



\- `OPENWEATHER\_API\_KEY`

\- `HOPSWORKS\_API\_KEY`

\- `GEMINI\_API\_KEY`



`.env.example` shows the same names for local use. The built-in `GITHUB\_TOKEN` is used to open issues and trigger training.



\## Repository layout



```

src/ingestion/   API clients, fusion, history download

src/features/    imputation, time and rolling features, 24 h targets, EDA

src/training/    baselines, SARIMAX, LSTM, train\_all, registry

src/agents/      forecast, alert, report, drift, llm, graph

src/monitoring/  ledger, LLM call log, log export

src/explain/     SHAP and LIME

dashboard/       Streamlit app

state/           latest agent outputs and log exports (committed by the bot)

docs/            report, results tables, figures, issues log

```



\## Running it



Everything runs on GitHub Actions: add the three secrets, then start \*\*Backfill features\*\*, \*\*Daily training\*\* and \*\*Forecast agent\*\* from the Actions tab. The dashboard is deployed on Streamlit Community Cloud from `dashboard/app.py`.



The development laptop blocked some compiled libraries (Hopsworks client, scikit-learn, PyTorch) through an Application Control policy, so those parts were developed and run on GitHub's runners. Details are in `docs/issues\_log.md`.



\## Known limitations



\- Only about 90 days of history, so models are weak on rain and hard on AQI (several R2 values are negative).

\- Rain amount is not predicted by a model; the current value is used.

\- Seasonal change (autumn into winter) keeps data drift high, and a retrain on the same rolling window cannot clear it.

\- PSI is unreliable for rain, which is mostly zeros.

\- The "last alert set" is kept in `state/agent\_state.json`, not in the ledger.



\## Documents



`docs/issues\_log.md` (issues and fixes), `docs/eda\_findings.md`, `docs/final\_comparison.md`, `docs/registry\_notes.md`, `docs/report.md`.


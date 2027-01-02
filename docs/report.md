\# AgentWeather: project report



Name: Laraib Imran

Repository: https://github.com/Laraib-223/agentweather

Dashboard: https://agentweather-bkdeztzov7wiph2vjavdca.streamlit.app



\## 1. Project overview



AgentWeather forecasts six weather and air-quality metrics for Rawalpindi, Pakistan, 24 hours ahead: AQI, temperature, precipitation (amount and rain probability), humidity, UV index and wind (speed and direction). Data is collected every hour by GitHub Actions and stored in the Hopsworks Feature Store. Models are trained every night and the best ones are kept in the Hopsworks Model Registry. A LangGraph graph with four agents (Forecast, Alert, Weather Report and Drift) runs every hour, and a Streamlit dashboard shows the forecasts, the news-style report, the alerts, the logs, the explanations and the drift results. Everything runs on GitHub Actions and free hosting.



The models beat a "same as 24 hours ago" baseline for most metrics, but rain is hard to forecast with only 90 days of data, and the seasonal change from autumn to winter keeps the drift detector busy. Both are discussed below.



\## 2. Tools and technology used



| Need | Tool used | Note |

|---|---|---|

| Language | Python 3.12 | |

| Weather and air data | OpenWeather and Open-Meteo | AQICN was tried and dropped (see section 3) |

| Feature store and model registry | Hopsworks | |

| Statistical model | SARIMAX (statsmodels) | Prophet not used |

| Classical ML | Ridge and Random Forest (scikit-learn) | |

| Deep learning | LSTM in PyTorch | TensorFlow not used |

| Agents | LangGraph | |

| LLM | Google Gemini API | Groq not used |

| Explainability | SHAP and LIME | both used |

| Automation | GitHub Actions | |

| Dashboard | Streamlit, hosted on Streamlit Community Cloud | |

| Version control | Git and GitHub | |



\## 3. Where I did not use the specified technology, and why



\- AQICN: the brief suggests OpenWeather and AQICN, and I tried AQICN first. Its API returned no usable station for Rawalpindi or Islamabad. A station id copied from the website gave "Unknown ID", a nearby-station search returned a station in Srinagar, India, the Islamabad US Embassy station had not reported since February 2026, and a search by bounding box returned no stations. I used OpenWeather (weather and air pollution) and Open-Meteo (weather, UV, rain probability and US AQI) instead. Open-Meteo also provides free hourly history, which made the backfill possible.

\- Groq: the brief names Groq as an example of a free LLM API, and it allows any LLM. The Groq sign-up page kept returning errors, so I used the Gemini API.

\- Prophet and TensorFlow: the brief allows "SARIMAX or Prophet" and "TensorFlow or PyTorch". I chose SARIMAX and PyTorch.

\- Training data from the Feature Store: the brief asks the training pipeline to fetch features from the Feature Store. The 90-day backfill was uploaded to the weather\_features feature group, but the nightly training and the hourly forecast rebuild the features from a fresh Open-Meteo download inside the GitHub runner, using the same code (src/features/build\_features.py). I did this because the live collector has gaps (GitHub skips scheduled runs) and because the Hopsworks client cannot run on my laptop, which made the runner the simplest place to keep training and feature code identical. The live hourly rows are stored in the raw\_observations feature group as an additional record.

\- Forecast state: the brief says the agents share state saved in the Forecast Ledger. Every forecast is logged to the ledger, but the small "what was the last alert set" memory that decides whether to write a new report is kept in state/agent\_state.json.



\## 4. Methodology of implementation



Data collection and fusion

\- Every hour the script src/ingestion/fetch\_all.py reads current data from OpenWeather (weather and air pollution) and Open-Meteo (weather, UV, rain probability and air quality). Every source keeps its own columns and fused columns are added: temperature, humidity, wind speed, PM2.5 and PM10 are averaged, wind direction is averaged as an angle, rain amount and probability come from Open-Meteo, and AQI is the Open-Meteo US AQI. Open-Meteo wind speed (km/h) is converted to m/s first.

\- The live collector was meant to run 24 times a day. In its first 12 days (9 to 21 December) GitHub ran it only about 34 times, because it delays and skips scheduled runs on a quiet repository. So the models train on 90 days of hourly Open-Meteo history (about 2,170 rows), and the live rows are extra data.



Imputation

\- Gaps of 1 to 3 hours are filled by linear interpolation, longer gaps copy the value from the same time the day before, and anything left is forward-filled for up to 6 hours. Every imputed row is flagged (was\_imputed and n\_imputed).

\- A self-test punches artificial gaps into the data and checks that they are filled and flagged. The downloaded history had no missing values, so the imputation matters mainly for the live collector.



Features and targets

\- Hour, day and month (also as sine and cosine), 1-hour and 3-hour changes, 6-hour and 24-hour rolling means, 24-hour rolling standard deviation, and the value from 24 hours earlier. Wind direction is converted to sine and cosine, because 359 and 1 degrees are close.

\- The target of each row is the value 24 hours later. The newest 24 rows have no target and are used only for forecasting.



Models

\- Split: time-based and never shuffled. The last 14 days are validation, with a 24-hour gap before them so that training targets cannot look into the validation period. About 1,789 rows were used for training and 336 for validation.

\- Models: a naive baseline (the value from 24 hours ago), SARIMAX (1,0,1)(1,0,1,24), Ridge, Random Forest and an LSTM (one layer, 64 units, 48-hour window, all targets together). Each is scored with RMSE, MAE and R2 per metric.

\- SARIMAX is slow, so it was scored on every sixth validation hour (52 forecasts) and compared with the naive baseline on the same points.

\- Registry: the best of Ridge, Random Forest and LSTM for each metric is stored in the Hopsworks Model Registry with its validation RMSE. A new model replaces the stored one only if its RMSE is lower. The nightly logs show both outcomes (models promoted and models kept).



Agents (LangGraph, run every hour)

\- Forecast Agent: loads the registered models, rebuilds the latest features, forecasts 24 hours ahead and writes every forecast to the forecast\_ledger group. A rule sets the rain amount to zero when the rain probability is below 20 percent, so the two never contradict each other.

\- Alert Agent: fixed rules decide hazards for all metrics (for example AQI of 101 or more, UV of 6 or more, temperature of 35 or more or 4 or less). Gemini writes one line each for the public, sensitive groups and outdoor workers.

\- Weather Report Agent: writes a news-style report once a day and again whenever the set of alerts changes, and is skipped otherwise.

\- Drift Agent: described in section 6.

\- LLM fallback: three Gemini models in turn (gemini-flash-lite-latest, gemini-3-flash-preview, gemini-3.1-flash-lite-preview), each with a timeout, then a fixed template. Incomplete or badly formatted replies count as failures. Every attempt is logged with its prompt, response, latency and status in agent\_call\_log, and failed attempts also go to failure\_log.



Logging and monitoring

\- All logs are stored in the Hopsworks Feature Store: forecast\_ledger, agent\_call\_log, failure\_log, alert\_log, report\_log and drift\_log. Recent copies are exported to the state folder so that the dashboard needs no keys.



Automation and dashboard

\- GitHub Actions: an hourly workflow collects data, an hourly workflow runs the agents, a nightly workflow trains and registers models (it can also be triggered by the Drift Agent), and manual workflows run the backfill, the EDA and the explainability figures.

\- The Streamlit dashboard shows the 24-hour forecasts, the news-style report, an agent activity view (alerts, LLM calls and failed calls), the EDA figures, SHAP and LIME, drift events and the model comparison.



\## 5. Model results



RMSE on the 14 held-out days, all hours (run of 23 December 2026). Lower is better.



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



SARIMAX against the naive baseline on the same 52 points: it beat the baseline on 8 of 9 targets and lost on AQI (25.843 against 24.156). Its temperature RMSE was 1.635 against 1.867, and its UV RMSE was 0.458 against 0.664.



What the results mean

\- The models clearly beat the baseline for AQI, humidity, rain probability and the wind values. Temperature and UV are about a tie, because their strong daily cycle makes yesterday's value a good forecast. Rain amount is the weak spot, so the forecast uses the current value.

\- Several R2 values are negative, especially for AQI and rain. The validation fortnight was different from the training period (the season was changing), and 90 days is a small sample.

\- Fairness notes: SARIMAX was scored on fewer points than the other models. The nightly run downloads fresh history, so the validation window moves by a few hours between runs, and a new model and the stored one are not scored on exactly the same window.



Explainability

\- SHAP was run on the Random Forest models for AQI, wind speed and temperature, and LIME on the Ridge model for AQI (figures in docs/figures and on the dashboard).

\- On the Random Forest model for AQI, the most important features (mean absolute SHAP value) are the current AQI (11.6), the day of the month (4.9), the 24-hour rolling mean of PM2.5 (4.6), the 24-hour rolling mean of temperature (2.3), the month as a sine (1.6), the 24-hour rolling standard deviation of PM2.5 (1.4) and the 24-hour rolling mean of humidity (1.1). The current AQI and the recent PM2.5 level make sense, because tomorrow's air quality depends mostly on today's. The high rank of the day of the month has no physical meaning. With only 90 days it probably acts as a stand-in for the time trend, so a next step is to remove the day and month features and check whether the error changes.

\## 6. Agent performance



Drift detection

\- Data drift is the population stability index (PSI) of the last 7 days against the training data, with a threshold of 0.25. Model drift is the recent forecast RMSE (from the ledger) divided by the validation RMSE, with a threshold of 1.5.

\- On 27 December data drift was found in 6 of 9 metrics (AQI PSI 3.25, temperature 4.27). Model drift could not be judged yet, because only 1 forecast had a known outcome. The agent triggered a retraining run and opened a GitHub Issue.

\- On 30 December data drift was found again in 6 of 9 metrics (AQI 3.77, temperature 4.02). Model drift was now measurable: UV index was flagged (2.09, later 2.25 against the 1.5 threshold), and the other metrics were below it (AQI 1.33, temperature 1.30, rain probability 0.53). The agent triggered another retraining run and opened a second Issue. Later checks during the cooldown logged "cooldown active" and did not trigger again.

\- From 26 December to 2 January the drift log holds 18 checks that found drift: 117 rows of data drift and 12 rows of model drift. Retraining was triggered on 20 logged rows (a few checks, because each check logs one row per drifted metric), and 109 rows were marked cooldown active. UV index was flagged most often. and closed with a comment.

\- Limits: a retrain on the same rolling 90-day window cannot clear a seasonal shift, so data drift stays high. PSI is unreliable for rain because it is mostly zeros (score 0.000). The UV model drift is probably inflated, because UV is near zero for half the day and its validation error is tiny.



LLM calls

\- The export covers 26 December to 2 January and holds 48 LLM calls (36 from the Alert Agent and 12 from the Weather Report Agent). 46 succeeded (95.8 percent). The median latency of successful calls was 1.0 s and the 95th percentile was 6.9 s.

\- 2 calls failed, both with HTTP 503 (service unavailable) from gemini-flash-lite-latest. Both times the chain moved on to gemini-3-flash-preview, which wrote the two alerts that the logs attribute to it, so the fallback worked in real use. The rule-based template was never needed.

\- During development, some Gemini models returned 404 for new users, one model timed out twice, and one reply was cut off mid-sentence. The final chain treats these as failures and moves to the next model.



Alert quality

\- Fixed rules decide hazards, so the alert level does not depend on the LLM. The LLM only writes the text.

\- In the first version, the public line only restated the status, for example "Air quality in Rawalpindi is currently at an index of 105.2, which is unhealthy for sensitive groups", while the lines for sensitive groups and workers already gave advice. After I changed the prompt to ask for a concrete action in every line, the public line also became advice, for example "Keep windows closed today and run an air purifier indoors if you have one". After I changed the prompt to ask for concrete actions, the text became useful, for example: "Close your windows today to keep the smog outside from drifting into your living spaces", "Children and older adults should reschedule any outdoor exercise or walks for another day" and "Outdoor workers ought to wear a fitted protective mask while completing their shifts today".

\- One small flaw: the text says "today" while the forecast covers the next 24 hours.

\- 34 alerts were logged in the export, all at the advisory level: 31 for air quality and 3 for humidity. No warning or severe alert occurred in this period, so the rules for heat, heavy rain and strong wind have not been tested on real data. 32 alerts were written by gemini-flash-lite-latest and 2 by gemini-3-flash-preview. The Weather Report Agent wrote 12 reports (7 daily and 5 because of a new alert), all by gemini-flash-lite-latest. Every hourly run writes the alert text again, even when nothing has changed, so the same advisory is repeated many times. A next step is to reuse the text while the alert stays the same.



Reliability of the scheduled runs

\- The Forecast agent workflow runs every hour. One run failed in the agent graph step on 31 December, and every run after it succeeded. Nothing was lost, because the next hourly run repeated the work. The forecast ledger holds forecasts from 32 different hours between 26 December and 2 January (about 7 days). The workflow is scheduled every hour, so most scheduled runs did not happen, which matches the earlier finding that GitHub skips scheduled runs on quiet repositories. One run failed, and all the others succeeded.

If an API key fails

\- If the Gemini key is missing, wrong or out of quota, each call tries three models and then uses the fixed template, so alerts and reports still appear and are marked as written by the template. The dashboard needs no key. If the Hopsworks or OpenWeather key fails, that hourly run fails and the next one retries, and the dashboard keeps showing the last good forecast.



\## 7. Issues faced and solutions



The full, dated list is in docs/issues\_log.md.



| Issue | Cause | Solution |

|---|---|---|

| AQICN returned no usable station | The API did not expose live stations for this area | Used OpenWeather and Open-Meteo |

| pip.exe and some libraries blocked on my laptop | Application Control policy | Used python -m pip, and ran Hopsworks, scikit-learn and PyTorch code on GitHub Actions |

| Hopsworks upload failed with a schema error (bigint against double) | A missing value turned integer columns into decimals | Cast all numeric columns to float and moved to a new feature group version |

| The live collector ran only about 34 times in 12 days | GitHub delays and skips scheduled runs on quiet repositories | Trained on the 90-day history and treated the live rows as extra data |

| SyntaxError in forecast.py on GitHub | A find-and-replace edit corrupted one line | Replace whole files and run a syntax check before pushing |

| Gemini models returned 404 or timed out, and one reply was cut off | Models closed to new users, slow models, a small output limit | Fixed list of models with timeouts, incomplete replies count as failures, fallback to the next model |

| Alert text only repeated the status | The model summarised instead of advising | Changed the prompt to ask for concrete actions |

| Rain amount contradicted rain probability | The rain amount used the current value | Set the rain amount to zero when the probability is below 20 percent |

| Data drift stayed high after retraining | Seasonal shift and a rolling reference window | Raised the cooldown to 72 hours and reported it as a limitation |

| git push rejected | The hourly bot also commits to the repository | Use git pull --rebase (set as the default) |

| Groq sign-up page returned errors | Problem on the provider's side | Used the Gemini API, which the brief allows |



\## 8. Limitations and next steps



\- Only about 90 days of data, so the models are weak on rain and AQI.

\- Rain amount is not predicted by a model.

\- The training and forecast features are rebuilt from a fresh download, not read from the Feature Store (section 3).

\- The last alert set is kept in a small file and not in the ledger.

\- Next steps: collect a full year of data so that seasons are covered, re-score stored models on each new validation window, and forecast rain with a classifier followed by an amount model.


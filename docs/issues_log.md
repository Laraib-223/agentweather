# Issues and fixes log

| Date | Issue | Cause | Fix |
|---|---|---|---|
| 2026-12-05 | `pip.exe` blocked | Device Guard policy on the laptop | Use `python -m pip` for all installs |
| 2026-12-05 | OpenWeather returned 401 | New API key was not active yet | Waited; worked two days later |
| 2026-12-07 | AQICN station id from website returned "Unknown ID" | Website station ids are not always valid in the API | Tried name, geo and search lookups |
| 2026-12-07 | AQICN geo lookup returned a station in Srinagar, India | Nearest station in the API was far from the city | Rejected geo lookup |
| 2026-12-07 | Islamabad US Embassy station last updated Feb 2026 | Station stopped reporting | Stopped using it |
| 2026-12-07 | AQICN map bounds returned 0 stations around Rawalpindi | No live stations exposed to the API for this area | Switched to OpenWeather air pollution and Open-Meteo air quality |
| 2026-12-07 | Wind speed units differ between sources | OpenWeather is m/s, Open-Meteo is km/h | Convert Open-Meteo to m/s before fusing |
| 2026-12-07 | Hopsworks install timed out | Slow connection to files.pythonhosted.org | Retried with a longer timeout |
| 2026-12-09 | Hopsworks client crashed on import: `confluent_kafka` DLL blocked | Laptop Application Control policy blocks the file | Run Hopsworks code from GitHub Actions, not the laptop |
| 2026-12-11 | Hopsworks upload failed: schema mismatch (bigint vs double) | A missing value turned integer columns into decimals | Cast all numeric columns to float and moved to raw_observations v2 |
| 2026-12-21 | Hourly workflow ran only about 34 times in 12 days | GitHub delays and skips scheduled runs on low-activity repos | Rely on the 90-day Open-Meteo backfill for training; keep the collector as extra data and impute gaps |
| 2026-12-22 | scikit-learn crashed on import: DLL blocked | Laptop Application Control policy blocks the file | Run model training on GitHub Actions, not the laptop |
| 2026-12-22 | Gemini generateContent call timed out after 60 s (model alias gemini-flash-latest) | Slow or overloaded model, or slow connection | Use a fixed model list with a 30 s timeout and a fallback order; log status and latency of every call |
| 2026-12-22 | Gemini 2.5 flash and flash-lite returned 404 | Models closed to new API users | Use the newer lite and preview models; keep model names in config so they can change |
| 2026-12-22 | gemini-3-flash-preview reply cut off mid-sentence | Probably the 300-token output limit used up by the model's thinking (not confirmed) | Raise the output limit and treat an incomplete reply as a failed call, then fall back |
| 2026-12-26 | Forecast agent run failed with SyntaxError in forecast.py | A Find and Replace in Notepad mixed two lines together | Replaced the whole file and added a py_compile check before pushing |
| 2026-12-26 | Alert text from the LLM stated the AQI but gave no advice | Prompt asked for advice but the model summarised the status | Keep the rule-based template as fallback; tighten the prompt and compare alert quality in the report |
| 2026-12-29 | Forecast showed rain amount while rain probability was near zero | Rain amount used the current value, which can be a leftover from a passing shower | Set rain amount to 0 when rain probability is under 20% |
| 2026-12-29 | git pull opened a merge screen and push was rejected | The hourly bot commits to the repo, so local and remote histories diverged | Use git pull --rebase (set as the default with git config pull.rebase true) |
| 2026-12-29 | Forecast showed rain amount while rain probability was near zero | Rain amount used the current value, which can be a leftover from a passing shower | Set rain amount to 0 when rain probability is under 20% |
| 2026-12-29 | git pull opened a merge screen and push was rejected | The hourly bot commits to the repo, so local and remote histories diverged | Use git pull --rebase (set as the default with git config pull.rebase true) |
| 2026-12-30 | Data drift stayed at 6 of 9 metrics after a retrain | Reference window is the same rolling 90-day download, so a seasonal shift cannot clear | Raised the retrain cooldown to 72 hours; report this as a limitation |
| 2026-12-30 | UV index flagged for model drift (recent RMSE about 2x validation) | UV is near zero for half the day, so errors look large against a tiny validation RMSE | Closed the issue with a comment; judge it against a longer history |

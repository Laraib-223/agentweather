# Agent performance (computed from the exported logs in state/)

The export keeps only the most recent rows of each log, so these numbers cover the recent period only.

## LLM calls
- Calls in the export: 39
- Successful: 37 (94.9%)
- Period: 2026-12-26 08:10:42.728888 to 2027-01-01 03:21:47.152618
- Latency of successful calls: median 1.1 s, 95th percentile 7.7 s

Status counts:
    status
    ok          37
    http_503     2

Calls per agent and model, by status:
    status                                 http_503  ok
    agent        model                                 
    alert_agent  gemini-3-flash-preview           0   2
                 gemini-flash-lite-latest         2  26
    report_agent gemini-flash-lite-latest         0   9

## Failed calls
- Failed calls logged: 2
By status:
    status
    http_503    2
By model:
    model
    gemini-flash-lite-latest    2

## Alerts
- Alerts written: 28
By level:
    level
    advisory    28
By metric:
    metric
    aqi         26
    humidity     2
By writer (a Gemini model or the rule template):
    model
    gemini-flash-lite-latest    26
    gemini-3-flash-preview       2

Earliest and latest alerts, to compare the wording:
- 2026-12-26 08:10:42.729711 | advisory | air quality unhealthy for sensitive groups | written by gemini-flash-lite-latest
  - Public: Air quality in Rawalpindi is currently at an index of 105.2, which is unhealthy for sensitive groups.
  - Sensitive: Children, older adults, and individuals with respiratory conditions should limit prolonged outdoor exertion today.
  - Workers: Outdoor workers are advised to take frequent breaks in shaded areas and monitor for any breathing discomfort.
- 2026-12-26 11:21:38.709641 | advisory | air quality unhealthy for sensitive groups | written by gemini-flash-lite-latest
  - Public: Air quality in Rawalpindi is currently at an index level of 102.2, which is unhealthy for sensitive groups.
  - Sensitive: Children, older adults, and individuals with respiratory conditions should limit prolonged outdoor exertion today.
  - Workers: Outdoor workers are advised to take frequent breaks in shaded areas and stay hydrated throughout their shifts.
- 2026-12-31 15:48:37.324916 | advisory | air quality unhealthy for sensitive groups | written by gemini-3-flash-preview
  - Public: Limit high-intensity outdoor exercise and choose indoor alternatives when possible.
  - Sensitive: Stay indoors as much as possible and keep your windows closed throughout the day.
  - Workers: Wear a protective mask while performing tasks outside to filter out airborne irritants.
- 2026-12-31 22:18:33.079116 | advisory | air quality unhealthy for sensitive groups | written by gemini-flash-lite-latest
  - Public: Limit your outdoor exercise and keep windows closed to keep the smog out of your living spaces.
  - Sensitive: Children, older adults, and anyone with respiratory conditions should stay indoors as much as possible today.
  - Workers: Outdoor workers should take frequent breaks in shaded areas and wear a tight-fitting mask while on duty.
- 2027-01-01 03:18:47.691257 | advisory | air quality unhealthy for sensitive groups | written by gemini-flash-lite-latest
  - Public: Keep windows closed today and reduce heavy outdoor exercise during peak pollution hours.
  - Sensitive: Children, older adults, and anyone with respiratory conditions should remain indoors as much as possible.
  - Workers: Outdoor workers should take frequent breaks in shaded areas and wear protective masks when physical exertion is required.

## Weather reports
- Reports written: 9
By trigger:
    reason
    daily        6
    new_alert    3
By writer:
    model
    gemini-flash-lite-latest    9

## Drift
- Checks that found drift: 14
- Drifted metric rows logged: 98
By drift type:
    drift_type
    data     90
    model     8
By metric:
    metric
    uv_index         22
    aqi              14
    humidity         14
    temp_c           14
    wind_speed_ms    14
    rain_prob        13
    wind_sin          4
    wind_cos          3
Actions taken:
    action
    cooldown_active      85
    retrain_triggered    13

## Forecast ledger
- Forecast rows in the export: 270
- Forecast runs: 27
- Period: 2026-12-26 07:00:00 to 2027-01-01 03:00:00
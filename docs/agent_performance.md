# Agent performance (computed from the exported logs in state/)

The export keeps only the most recent rows of each log, so these numbers cover the recent period only.

## LLM calls
- Calls in the export: 48
- Successful: 46 (95.8%)
- Period: 2026-12-26 08:10:42.728888 to 2027-01-02 16:40:44.783088
- Latency of successful calls: median 1.0 s, 95th percentile 6.9 s

Status counts:
    status
    ok          46
    http_503     2

Calls per agent and model, by status:
    status                                 http_503  ok
    agent        model                                 
    alert_agent  gemini-3-flash-preview           0   2
                 gemini-flash-lite-latest         2  32
    report_agent gemini-flash-lite-latest         0  12

## Failed calls
- Failed calls logged: 2
By status:
    status
    http_503    2
By model:
    model
    gemini-flash-lite-latest    2

## Alerts
- Alerts written: 34
By level:
    level
    advisory    34
By metric:
    metric
    aqi         31
    humidity     3
By writer (a Gemini model or the rule template):
    model
    gemini-flash-lite-latest    32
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
- 2027-01-02 01:44:35.864802 | advisory | air quality unhealthy for sensitive groups | written by gemini-flash-lite-latest
  - Public: Keep windows closed to prevent outdoor pollution from entering your living spaces today.
  - Sensitive: Children, older adults, and anyone with respiratory conditions should avoid prolonged outdoor exertion.
  - Workers: Outdoor laborers should take frequent breaks in shaded areas and wear supportive masks during heavy tasks.
- 2027-01-02 09:40:37.867865 | advisory | air quality unhealthy for sensitive groups | written by gemini-flash-lite-latest
  - Public: Keep windows closed today and use air purifiers indoors if you have them available.
  - Sensitive: Children, older adults, and anyone with respiratory conditions should avoid outdoor exercise entirely.
  - Workers: Outdoor workers should take frequent breaks in shaded areas and wear a well-fitted mask during shifts.
- 2027-01-02 16:40:44.783824 | advisory | air quality unhealthy for sensitive groups | written by gemini-flash-lite-latest
  - Public: Keep windows closed today and run an air purifier indoors if you have one.
  - Sensitive: Children, older adults, and anyone with respiratory conditions should avoid outdoor exercise.
  - Workers: Outdoor laborers should take frequent breaks in shaded areas and wear protective masks.

## Weather reports
- Reports written: 12
By trigger:
    reason
    daily        7
    new_alert    5
By writer:
    model
    gemini-flash-lite-latest    12

## Drift
- Checks that found drift: 18
- Drifted metric rows logged: 129
By drift type:
    drift_type
    data     117
    model     12
By metric:
    metric
    uv_index         30
    aqi              18
    wind_speed_ms    18
    temp_c           18
    humidity         17
    rain_prob        13
    wind_sin          8
    wind_cos          7
Actions taken:
    action
    cooldown_active      109
    retrain_triggered     20

## Forecast ledger
- Forecast rows in the export: 320
- Forecast runs: 32
- Period: 2026-12-26 07:00:00 to 2027-01-02 16:00:00
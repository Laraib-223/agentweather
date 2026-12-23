\# Model registry notes



Nine models are registered in the Hopsworks Model Registry, one per target (weather\_aqi, weather\_temp\_c, weather\_precip\_mm, weather\_rain\_prob, weather\_humidity, weather\_uv\_index, weather\_wind\_speed\_ms, weather\_wind\_sin, weather\_wind\_cos). Each stores its validation RMSE and the naive baseline RMSE as metrics.



\## Promotion rule

src/training/registry.py compares the new model's validation RMSE with the best registered one. It registers a new version only if the new RMSE is lower; otherwise it prints KEEP and changes nothing.



\## First run (2026-12-23)

All nine were promoted (no previous versions existed). The KEEP branch has not been exercised yet.



\## Known limitation

For precip\_mm the registered LSTM (RMSE 0.229) does not beat the naive baseline (0.168). The forecast agent should use the naive value for this metric and the report should say so.


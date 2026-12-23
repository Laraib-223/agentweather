import json
import os
import shutil
import tempfile
from pathlib import Path

import hopsworks
from dotenv import load_dotenv

load_dotenv()
project = hopsworks.login(api_key_value=os.getenv("HOPSWORKS_API_KEY"))
mr = project.get_model_registry()
best = json.load(open("docs/best_models.json"))

for metric, info in best.items():
    name = f"weather_{metric}"
    new_rmse = float(info["rmse"])
    try:
        # Replace the current model only when the new one scores better on validation
        try:
            current = mr.get_best_model(name, "rmse", "min")
        except Exception:
            current = None
        old_rmse = None
        if current is not None:
            old_rmse = (current.training_metrics or {}).get("rmse")
        if old_rmse is not None and new_rmse >= float(old_rmse):
            print(f"KEEP {name}: new rmse {new_rmse:.3f} is not better than current {float(old_rmse):.3f}")
            continue

        folder = Path(tempfile.mkdtemp())
        if info["model"] == "lstm":
            shutil.copy("models/lstm.pt", folder)
            shutil.copy("models/lstm_scaler.json", folder)
        else:
            shutil.copy(f"models/{info['model']}_{metric}.joblib", folder)

        model = mr.python.create_model(
            name=name,
            metrics={"rmse": new_rmse, "naive_rmse": float(info["naive_rmse"])},
            description=f"{info['model']} for 24h-ahead {metric} (Rawalpindi). Validation RMSE {new_rmse:.3f}",
        )
        model.save(str(folder))
        old = "none" if old_rmse is None else f"{float(old_rmse):.3f}"
        print(f"PROMOTED {name}: {info['model']} rmse {new_rmse:.3f} (previous {old})")
    except Exception as e:
        print(f"FAILED {name}: {type(e).__name__} {str(e)[:200]}")
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
os.environ["GEMINI_API_KEY"] = "deliberately-wrong-key"  # simulates a failed key

from llm import call_llm  # noqa: E402
from monitoring import llm_log  # noqa: E402

text, model = call_llm("fallback_test", "Say hello in one sentence.", "TEMPLATE TEXT USED")
print("Result came from:", model)
print("Text:", text)
for c in llm_log.CALLS:
    print(f"  {c['model']}: {c['status']}")
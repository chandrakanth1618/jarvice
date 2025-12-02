import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

HYPERBOLIC_API_KEY = os.getenv("HYPERBOLIC_API_KEY", "")
TESSERACT_PATH = os.getenv("TESSERACT_PATH", "")

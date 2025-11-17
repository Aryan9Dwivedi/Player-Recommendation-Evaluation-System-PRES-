from pathlib import Path
import os
from dotenv import load_dotenv

# This file: C:\Code Base\Hackathon\PRES\backend\app\config.py
# backend directory = ...\PRES\backend
BACKEND_DIR = Path(__file__).resolve().parents[1]

# PRES root = one level above backend
PRES_DIR = BACKEND_DIR.parent

# Load .env from PRES root if present (optional)
ENV_PATH = PRES_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)

# Data folder: C:\Code Base\Hackathon\PRES\backend\data\raw
DATA_RAW_DIR = BACKEND_DIR / "data" / "raw" 

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
DEFAULT_TEAM = "Chicago Fire"

import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

def database_url():
    return os.getenv("DATABASE_URL", str(ROOT / "agentwork.db"))

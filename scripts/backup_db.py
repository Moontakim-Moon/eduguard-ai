"""Create a consistent copy of the SQLite database (safe while the app is running).

Usage:  python scripts/backup_db.py            -> backups/eduguard-YYYYmmdd-HHMMSS.sqlite3
"""

import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_dotenv  # noqa: E402

load_dotenv()
source = Path(os.environ.get("DATABASE_PATH", ROOT / "instance" / "eduguard.sqlite3"))
if not source.is_absolute():
    source = ROOT / source
target_dir = ROOT / "backups"
target_dir.mkdir(exist_ok=True)
target = target_dir / f"eduguard-{datetime.now():%Y%m%d-%H%M%S}.sqlite3"

with sqlite3.connect(source) as src, sqlite3.connect(target) as dst:
    src.backup(dst)
print(f"Backup written to {target}")

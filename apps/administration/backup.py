import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

from decouple import config
from django.conf import settings


def backup_dir():
    d = Path(settings.BACKUP_DIR)
    d.mkdir(parents=True, exist_ok=True)
    return d


def create_backup():
    db = settings.DATABASES["default"]
    base = Path(config("PG_BIN", default=r"C:\Program Files\PostgreSQL\18\bin"))
    exe = base / ("pg_dump.exe" if os.name == "nt" else "pg_dump")
    if not exe.exists():
        return False, f"pg_dump introuvable : {exe}. Indiquez PG_BIN dans le fichier .env."
    target = backup_dir() / f"labcom_{datetime.now():%Y%m%d_%H%M%S}.dump"
    env = os.environ.copy()
    env["PGPASSWORD"] = str(db["PASSWORD"])
    cmd = [str(exe), "-h", db["HOST"] or "localhost", "-p", str(db["PORT"] or 5432),
           "-U", db["USER"], "-F", "c", "-f", str(target), db["NAME"]]
    try:
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, errors="replace", timeout=600)
    except Exception as e:
        return False, str(e)
    if r.returncode != 0:
        if target.exists():
            target.unlink()
        return False, (r.stderr or "Erreur inconnue")[:300]
    return True, target.name


def list_backups():
    items = []
    for p in backup_dir().glob("labcom_*.dump"):
        st = p.stat()
        items.append({"name": p.name, "size_mb": round(st.st_size / 1048576, 2),
                      "date": datetime.fromtimestamp(st.st_mtime), "mtime": st.st_mtime})
    items.sort(key=lambda x: x["mtime"], reverse=True)
    return items


def prune(days):
    limit = time.time() - days * 86400
    removed = 0
    for p in backup_dir().glob("labcom_*.dump"):
        if p.stat().st_mtime < limit:
            p.unlink()
            removed += 1
    return removed

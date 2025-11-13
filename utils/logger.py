import json, os, datetime, threading
from typing import Any, Dict
LOG_PATH = os.environ.get("CHATML_LOG_PATH", "logs/chatml.log")
_LOCK = threading.Lock()
def log_chatml(record: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    rec = dict(record)
    rec["ts"] = datetime.datetime.utcnow().isoformat() + "Z"
    line = json.dumps(rec, ensure_ascii=False)
    with _LOCK:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")

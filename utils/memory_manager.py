import json, os, threading
from typing import List, Dict
MEM_PATH = os.environ.get("CHATML_MEMORY_PATH", "data/memory.json")
_LOCK = threading.Lock()
def _ensure_file():
    os.makedirs(os.path.dirname(MEM_PATH), exist_ok=True)
    if not os.path.exists(MEM_PATH):
        with open(MEM_PATH, "w", encoding="utf-8") as f:
            json.dump({}, f)
def get_history(session_id: str) -> List[Dict]:
    _ensure_file()
    with _LOCK:
        with open(MEM_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    return data.get(session_id, [])
def set_history(session_id: str, history: List[Dict]) -> None:
    _ensure_file()
    with _LOCK:
        with open(MEM_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        data[session_id] = history
        with open(MEM_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
def append_message(session_id: str, role: str, content: str) -> None:
    hist = get_history(session_id)
    hist.append({ "role": role, "content": content })
    set_history(session_id, hist)

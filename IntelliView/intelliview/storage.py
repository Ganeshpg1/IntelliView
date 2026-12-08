import json
from pathlib import Path

def save_session(session_id: str, data: dict) -> str:
    folder = Path("session_data")
    folder.mkdir(exist_ok=True)
    path = folder / f"{session_id}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)

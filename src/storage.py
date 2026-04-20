import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any


class Storage:
    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.content_dir = project_root / "content"
        self.data_dir = project_root / "data"
        self.reports_dir = project_root / "reports"
        self.content_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def write_json(self, path: Path, payload: Any) -> None:
        serializable = asdict(payload) if is_dataclass(payload) else payload
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(serializable, indent=2), encoding="utf-8")

    def append_jsonl(self, path: Path, payload: Any) -> None:
        serializable = asdict(payload) if is_dataclass(payload) else payload
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(serializable) + "\n")

    def read_json(self, path: Path) -> Any:
        return json.loads(path.read_text(encoding="utf-8"))

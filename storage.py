from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class FileBackend:
    def __init__(self, base_dir: str = "outputs") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def ensure_dir(self, *parts: str) -> Path:
        path = self.base_dir.joinpath(*parts)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def write_json(self, relative_path: str, data: Any) -> Path:
        path = self.base_dir / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        return path

    def read_json(self, relative_path: str) -> Any:
        path = self.base_dir / relative_path
        return json.loads(path.read_text(encoding="utf-8"))

    def write_text(self, relative_path: str, text: str) -> Path:
        path = self.base_dir / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def read_text(self, relative_path: str) -> str:
        path = self.base_dir / relative_path
        return path.read_text(encoding="utf-8")


def make_run_id() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def create_run_dirs(backend: FileBackend, run_id: str) -> None:
    backend.ensure_dir("datasets", run_id)
    backend.ensure_dir("policies", run_id)
    backend.ensure_dir("scenarios", run_id)
    backend.ensure_dir("reports", run_id)
    backend.ensure_dir("debug", run_id)
import re
import uuid
from pathlib import Path

import aiofiles

_SAFE_SEGMENT = re.compile(r"[^a-zA-Z0-9._-]+")


def _safe_name(name: str) -> str:
    return _SAFE_SEGMENT.sub("_", name)[:200]


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self._root = root
        self._root.mkdir(parents=True, exist_ok=True)

    def project_dir(self, project_id: uuid.UUID) -> Path:
        path = self._root / "projects" / str(project_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def document_path(self, project_id: uuid.UUID, filename: str) -> Path:
        return self.project_dir(project_id) / "documents" / f"{uuid.uuid4()}_{_safe_name(filename)}"

    def portrait_path(self, project_id: uuid.UUID, filename: str) -> Path:
        return self.project_dir(project_id) / "portrait" / _safe_name(filename)

    def artifact_path(self, project_id: uuid.UUID, kind: str, ext: str) -> Path:
        directory = self.project_dir(project_id) / "artifacts" / kind
        directory.mkdir(parents=True, exist_ok=True)
        return directory / f"{uuid.uuid4()}.{ext.lstrip('.')}"

    async def write_bytes(self, path: Path, data: bytes) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(path, "wb") as handle:
            await handle.write(data)
        return str(path.resolve())

    async def write_text(self, path: Path, text: str) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(path, "w", encoding="utf-8") as handle:
            await handle.write(text)
        return str(path.resolve())

    def resolve(self, storage_path: str) -> Path:
        path = Path(storage_path).resolve()
        if not str(path).startswith(str(self._root.resolve())):
            msg = "Path escapes storage root"
            raise ValueError(msg)
        return path

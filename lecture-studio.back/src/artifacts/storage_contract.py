from pathlib import Path

from pydantic import BaseModel


class ArtifactRef(BaseModel):
    kind: str
    storage_path: str
    revision: int = 1


def safe_artifact_path(*, root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not str(path).startswith(str(root.resolve())):
        msg = "Artifact path escapes storage root"
        raise ValueError(msg)
    return path

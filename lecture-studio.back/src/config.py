from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://lecture_studio:lecture_studio@127.0.0.1:55432/lecture_studio"
    redis_url: str = "redis://127.0.0.1:56379/0"
    storage_root: Path = Field(default=Path(".data/storage"))

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"])

    ollama_base_url: str = "http://192.168.16.176:8181/v1"
    models_api_key: str = ""
    llm_model: str = "qwen3.5:9b-q4_K_M"
    embedding_model: str = "bge-m3:latest"

    keycloak_issuer: str = "http://127.0.0.1:8080/realms/lecture-studio"
    keycloak_audience: str = "lecture-studio"
    keycloak_jwks_url: str = "http://127.0.0.1:8080/realms/lecture-studio/protocol/openid-connect/certs"
    auth_disabled: bool = False

    ssh_host: str = ""
    ssh_user: str = ""
    ssh_port: int = 22
    ssh_key_path: str = ""
    ssh_compose_dir: str = "~/tiu.lecture-studio"
    ssh_media_work_dir: str = "~/tiu.lecture-studio/.data/media"

    # local | ssh | stub | auto (prefer local docker sock, then SSH, else stub)
    media_mode: str = "auto"
    media_compose_dir: Path = Field(default=Path(""))
    # Path inside the API container where host MEDIA_WORK_DIR is mounted.
    ls_media_work_dir: Path = Field(default=Path("/media-work"))


def get_settings() -> Settings:
    return Settings()

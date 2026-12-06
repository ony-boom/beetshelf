from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from BEETSHELF_* environment variables."""

    model_config = SettingsConfigDict(env_prefix="BEETSHELF_")

    host: str = "127.0.0.1"
    port: int = 8338
    # Unset: beets' own lookup ($BEETSDIR, then ~/.config/beets/config.yaml).
    beets_config: Path | None = None
    log_level: Literal["debug", "info", "warning", "error"] = "info"
    log_json: bool = False

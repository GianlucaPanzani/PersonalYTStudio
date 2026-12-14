"""Impostazioni locali. Nessuna creazione di file durante la validazione."""
import os
import sys
from hashlib import sha256
from pathlib import Path
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from .errors import ErrorCode, StudioError


def local_data() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    return (Path(base) if base else Path.home() / "AppData/Local") / "YTStudio"


def default_model() -> Path:
    if sys.platform == "win32":
        return local_data() / "Models/ggml-small.bin"
    return Path("~/.local/share/YTStudio/models/ggml-small.bin")


def default_cache() -> Path:
    if sys.platform == "win32":
        return local_data() / "Cache"
    base = "Library/Caches" if sys.platform == "darwin" else ".cache"
    return Path.home() / base / "YTStudio"


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, validate_default=True)
    yt_root: Path
    cache_base: Path = Field(default_factory=default_cache)
    language: str = Field(default="it", pattern=r"^[a-z]{2,3}$")
    ollama_url: HttpUrl = HttpUrl("http://127.0.0.1:11434")
    ollama_model: str = Field(default="qwen3:4b", min_length=1)
    whisper_model: Path = Field(default_factory=default_model)

    @field_validator("yt_root")
    @classmethod
    def validate_root(cls, path: Path) -> Path:
        try:
            root = path.expanduser().resolve(strict=True)
            if root.is_dir() and os.access(root, os.R_OK | os.X_OK):
                return root
        except (OSError, RuntimeError, ValueError):
            pass
        raise StudioError(ErrorCode.ROOT_INVALID, "Cartella YT inesistente o inaccessibile.")

    @field_validator("cache_base", "whisper_model")
    @classmethod
    def absolute_path(cls, path: Path) -> Path:
        return path.expanduser().resolve()

    @field_validator("ollama_url")
    @classmethod
    def local_only(cls, url: HttpUrl) -> HttpUrl:
        if (url.host not in {"127.0.0.1", "[::1]", "localhost"}
                or url.username or url.password or url.query or url.fragment
                or url.path != "/"):
            raise ValueError("Usare solo l'origine locale di Ollama.")
        return url

    @property
    def cache_dir(self) -> Path:
        key = sha256(os.fsencode(self.yt_root)).hexdigest()[:24]
        return self.cache_base / key

    @model_validator(mode="after")
    def separate_cache(self) -> Self:
        cache = self.cache_dir.resolve()
        if (cache.is_relative_to(self.yt_root) or self.yt_root.is_relative_to(cache)
                or self.cache_dir.is_symlink() or self.cache_dir.is_junction()
                or any(p.exists() and not p.is_dir() for p in (self.cache_base, cache))):
            raise ValueError("La cache deve essere separata dalla raccolta YT.")
        return self

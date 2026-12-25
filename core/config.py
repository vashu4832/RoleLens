import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values


@dataclass(frozen=True)
class Config:
    key: str = field(default="", repr=False)
    model: str = "gemini-3.1-flash-lite"
    embedding: str = "gemini-embedding-2"
    password: str = field(default="", repr=False)
    fallback: str = "gemini-3.5-flash-lite"

    @property
    def generation_models(self):
        if self.fallback and self.fallback.casefold() not in {"off", self.model.casefold()}:
            return (self.model, self.fallback)
        return (self.model,)


def load_config(secrets=None):
    local = dotenv_values(Path(__file__).resolve().parents[1] / ".env", interpolate=False)

    def read(name, default=""):
        try:
            secret = secrets.get(name) if secrets is not None else None
        except FileNotFoundError:
            secret = None
        return str(os.getenv(name) or secret or local.get(name) or default).strip()

    return Config(
        read("GEMINI_API_KEY"),
        read("GEMINI_MODEL", Config.model),
        read("GEMINI_EMBEDDING_MODEL", Config.embedding),
        read("APP_ACCESS_PASSWORD"),
        read("GEMINI_FALLBACK_MODEL", Config.fallback),
    )

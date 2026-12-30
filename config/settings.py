import os
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import AnyHttpUrl, BaseModel, Field, SecretStr

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseModel):
    mode: Literal["demo", "local", "live"] = "demo"
    rapidapi_key: SecretStr = SecretStr("")
    ollama_model: str = Field(default="ollama/llama3.2", pattern=r"^ollama/[\w./:-]+$")
    ollama_base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:11434")
    llm_temperature: float = Field(default=0.3, ge=0, le=1)
    agent_timeout_seconds: int = Field(default=300, ge=1, le=900)
    api_timeout_seconds: int = Field(default=15, ge=1, le=60)
    max_workers: int = Field(default=1, ge=1, le=5)
    log_level: Literal["INFO", "DEBUG", "WARNING", "ERROR"] = "INFO"

    @classmethod
    def load(cls):
        env = {**dotenv_values(ROOT / ".env"), **os.environ}
        names = {k: k.upper() for k in cls.model_fields}
        names["mode"] = "APP_MODE"
        return cls(**{k: env[v] for k, v in names.items() if env.get(v)})

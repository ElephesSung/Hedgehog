from __future__ import annotations
from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

def _b(v: str, default: bool) -> bool:
    s = (v or str(default)).strip().lower()
    return s in {"1", "true", "yes", "y", "on"}

@dataclass(frozen=True)
class Settings:
    ollama_url: str
    ollama_model: str
    db_path: str
    max_projects_default: int
    rate_limit_seconds_default: float
    user_agent: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_pass: str
    smtp_from: str
    smtp_tls: bool

def load_settings() -> Settings:
    return Settings(
        ollama_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b-instruct"),
        db_path=os.getenv("DB_PATH", "./data/badger.sqlite"),
        max_projects_default=int(os.getenv("MAX_PROJECTS_DEFAULT", "300")),
        rate_limit_seconds_default=float(os.getenv("RATE_LIMIT_SECONDS_DEFAULT", "1.2")),
        user_agent=os.getenv("USER_AGENT", "badger-phd-hunter/0.1 (+local)"),
        smtp_host=os.getenv("SMTP_HOST", ""),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_user=os.getenv("SMTP_USER", ""),
        smtp_pass=os.getenv("SMTP_PASS", ""),
        smtp_from=os.getenv("SMTP_FROM", "BADGER PhD Hunter <badger@localhost>"),
        smtp_tls=_b(os.getenv("SMTP_TLS", "true"), True),
    )
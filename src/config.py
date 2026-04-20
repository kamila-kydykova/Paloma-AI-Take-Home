import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:  # Optional dependency for local .env loading
    load_dotenv = None

if load_dotenv:
    load_dotenv()


def _as_bool(value: str, default: bool = True) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y"}


@dataclass
class Settings:
    openai_api_key: str
    openai_model: str
    hubspot_access_token: str
    hubspot_base_url: str
    default_dry_run: bool



def load_settings() -> Settings:
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
        hubspot_access_token=os.getenv("HUBSPOT_ACCESS_TOKEN", "").strip(),
        hubspot_base_url=os.getenv("HUBSPOT_BASE_URL", "https://api.hubapi.com").strip(),
        default_dry_run=_as_bool(os.getenv("DEFAULT_DRY_RUN"), default=True),
    )

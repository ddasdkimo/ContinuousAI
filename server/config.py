from pathlib import Path

from pydantic_settings import BaseSettings

_ENV_FILE = Path(__file__).parent / ".env"


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5433/continuous_ai"
    secret_key: str = "change-me-to-a-random-secret-key"
    access_token_expire_minutes: int = 1440
    agent_heartbeat_timeout_seconds: int = 60

    model_config = {"env_file": str(_ENV_FILE)}


settings = Settings()

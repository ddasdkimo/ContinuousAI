from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/continuous_ai"
    secret_key: str = "change-me-to-a-random-secret-key"
    access_token_expire_minutes: int = 1440
    agent_heartbeat_timeout_seconds: int = 60

    model_config = {"env_file": ".env"}


settings = Settings()

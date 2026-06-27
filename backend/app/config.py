"""Central application configuration loaded from environment variables."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", protected_namespaces=())

    # --- Core ---
    app_name: str = "AudioShield"
    api_v1_prefix: str = "/api"
    environment: str = "development"

    # --- Security ---
    secret_key: str = "change-me-in-production-please-use-a-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 1 day

    # --- Database ---
    # Defaults to a local SQLite file so the backend runs with zero infra.
    # docker-compose overrides this with the PostgreSQL DSN.
    database_url: str = "sqlite:///./audioshield.db"

    # --- Redis / Celery ---
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # --- Uploads ---
    upload_dir: str = "./uploads"
    max_upload_mb: int = 25
    allowed_extensions: set[str] = {".wav", ".mp3", ".flac", ".ogg"}
    min_audio_seconds: float = 0.4
    max_audio_seconds: float = 600.0

    # --- ML ---
    model_weights_path: str = "./weights"  # where trained .pt files live
    sample_rate: int = 16000
    n_mfcc: int = 40
    n_mels: int = 128

    # --- CORS ---
    cors_origins: list[str] = ["http://localhost", "http://localhost:5173", "http://localhost:3000"]

    # --- Rate limiting ---
    rate_limit_per_minute: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

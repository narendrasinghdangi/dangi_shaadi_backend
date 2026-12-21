from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    mongo_uri: str
    mongo_db_name: str = "dangi_shaadi"
    jwt_secret: str
    jwt_expire_days: int = 60
    whatsapp_number: str = "919999999999"
    admin_key: str = ""
    admin_phones: str = ""   # comma separated; cannot be registered publicly, create with `make create-admin`
    free_swipes_per_day: int = 5
    price_month: int = 49
    price_year: int = 199
    cors_origins: str = "*"   # comma-separated list of allowed origins; default * = every origin (auth uses a Bearer header, not cookies)


@lru_cache
def get_settings() -> Settings:
    return Settings()

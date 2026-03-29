from pydantic_settings import BaseSettings, SettingsConfigDict


class IngestSettings(BaseSettings):
    postgres_dsn: str = "postgresql+psycopg://postgres:postgres@localhost:5432/ashare"
    clickhouse_dsn: str = "clickhouse://default:@localhost:9000/default"
    redis_url: str = "redis://localhost:6379/0"
    tushare_token: str = ""
    backfill_lookback_days: int = 5

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)


settings = IngestSettings()

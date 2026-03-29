from pydantic_settings import BaseSettings, SettingsConfigDict


class IngestSettings(BaseSettings):
    postgres_dsn: str = "postgresql+psycopg://postgres:postgres@localhost:5432/ashare"
    clickhouse_dsn: str = "clickhouse://default:@localhost:9000/default"
    redis_url: str = "redis://localhost:6379/0"
    tushare_token: str = ""

    timezone: str = "Asia/Shanghai"
    history_start_date: str = "20100101"
    refresh_lookback_days: int = 7
    backfill_lookback_days: int = 5

    bootstrap_batch_days: int = 3
    bootstrap_window_days: int = 120
    bootstrap_interval_seconds: int = 20

    refresh_interval_minutes: int = 30
    stock_basic_interval_hours: int = 12

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")


settings = IngestSettings()

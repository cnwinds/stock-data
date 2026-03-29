from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "dev"
    app_name: str = "ashare-data-platform"
    api_host: str = "0.0.0.0"
    api_port: int = 8080

    postgres_dsn: str = "postgresql+psycopg://postgres:postgres@localhost:5432/ashare"
    clickhouse_dsn: str = "clickhouse://default:@localhost:9000/default"
    redis_url: str = "redis://localhost:6379/0"

    store_backend: str = "memory"  # memory | hybrid

    tushare_token: str = ""
    qmt_endpoint: str = "tcp://127.0.0.1:9101"
    qmt_source_id: str = "gj-qmt"

    backfill_lookback_days: int = 5
    snapshot_stale_ms: int = 3000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")


settings = Settings()

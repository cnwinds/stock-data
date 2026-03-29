from pydantic_settings import BaseSettings, SettingsConfigDict


class StreamSettings(BaseSettings):
    redis_url: str = "redis://localhost:6379/0"
    clickhouse_dsn: str = "clickhouse://default:@localhost:9000/default"
    qmt_endpoint: str = "tcp://127.0.0.1:9101"
    qmt_source_id: str = "gj-qmt"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")


settings = StreamSettings()

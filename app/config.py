from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    secret_key: SecretStr = Field(min_length=32)
    database_url: str
    token_expire_minutes: int = 60
    admin_username: str = "admin"
    admin_password: SecretStr
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-haiku-5-5"
    readonly_database_url: SecretStr | None = None


settings = Settings()

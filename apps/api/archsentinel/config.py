from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ARCHSENTINEL_", env_file=".env", extra="ignore")

    app_name: str = "ArchSentinel AI"
    database_url: str = "sqlite:///./archsentinel.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_repository_files: int = 5_000
    max_repository_bytes: int = 100_000_000
    workspace_root: Path = Path(__file__).resolve().parents[3]
    deepseek_api_key: SecretStr | None = Field(default=None, validation_alias="DEEPSEEK_API_KEY")
    deepseek_base_url: str = Field(default="https://api.deepseek.com", validation_alias="DEEPSEEK_BASE_URL")
    deepseek_timeout_seconds: float = 90.0
    deepseek_max_retries: int = 2
    deepseek_pricing_file: Path = Path("config/deepseek-pricing.json")
    benchmark_default_budget_usd: float = 2.0
    benchmark_default_max_requests: int = 60
    benchmark_default_output_tokens: int = 1_200

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_pricing_file(self) -> Path:
        path = self.deepseek_pricing_file
        return path if path.is_absolute() else self.workspace_root / path


settings = Settings()

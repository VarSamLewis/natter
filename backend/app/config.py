from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "Natter API"
    version: str = "0.0.1"
    debug: bool = False
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Database
    database_url: str = "sqlite+aiosqlite:///./natter.db"

    # Gemini — OpenAI-compatible endpoint
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"

    # Title / summary generation model
    title_model: str = "gemini-2.0-flash"
    title_max_tokens: int = 20

    # Auth / JWT
    secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiry_days: int = 7

    # Encryption key for API keys stored in DB.
    # Generate with: python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    encryption_key: str = ""

    # Queue
    request_queue_maxsize: int = 100

    # Token cost estimates (USD per 1k tokens) used for usage audit logging.
    default_prompt_cost_per_1k: float = 0.0005
    default_completion_cost_per_1k: float = 0.0015


settings = Settings()

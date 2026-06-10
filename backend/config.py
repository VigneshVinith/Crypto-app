from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    coingecko_base_url: str = "https://api.coingecko.com/api/v3"
    fetch_interval_minutes: int = 5
    top_n_coins: int = 10
    db_url: str = "sqlite+aiosqlite:///./crypto.db"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = {"env_file": ".env"}


settings = Settings()

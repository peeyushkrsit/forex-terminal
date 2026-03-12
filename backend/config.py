"""
Configuration management using Pydantic Settings.
Loads environment variables from .env file.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = Field(default="Forex Trading Terminal", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")

    # API Keys
    finnhub_api_key: str = Field(default="", env="FINNHUB_API_KEY")
    news_api_key: str = Field(default="", env="NEWS_API_KEY")

    # Database
    database_url: str = Field(default="sqlite:///./data/forex_terminal.db", env="DATABASE_URL")

    # Trading Account
    account_balance: float = Field(default=10000.0, env="ACCOUNT_BALANCE")
    default_risk_percent: float = Field(default=1.0, env="DEFAULT_RISK_PERCENT")
    max_risk_percent: float = Field(default=2.0, env="MAX_RISK_PERCENT")

    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        env="CORS_ORIGINS",
    )

    # WebSocket
    ws_heartbeat_interval: int = Field(default=30, env="WS_HEARTBEAT_INTERVAL")
    quote_update_interval: float = Field(default=5.0, env="QUOTE_UPDATE_INTERVAL")

    # ML Models
    models_dir: str = Field(default="./models", env="MODELS_DIR")
    sentiment_model: str = Field(default="ProsusAI/finbert", env="SENTIMENT_MODEL")

    # Forex Pairs
    forex_pairs: List[str] = Field(
        default=[
            "EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD",
            "USD/CAD", "USD/CHF", "NZD/USD", "EUR/GBP",
        ],
        env="FOREX_PAIRS",
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


# Singleton settings instance
settings = Settings()

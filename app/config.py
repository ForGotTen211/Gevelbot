import json
import os
from typing import List, Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Defaults(BaseModel):
    training_text: str = "Default training text. Please update via Admin Bot."
    contact_text: str = "Default contact info. Please update via Admin Bot."
    guide_name: str = "Premium Guide"
    guide_description: str = "A very useful guide."
    guide_price: int = 100
    guide_discount_price: int = 0
    guide_file_path: str = "data/guide.pdf"


class Config(BaseSettings):
    # Core settings
    user_bot_token: str
    admin_bot_token: str
    payment_provider_token: str = ""
    superadmin_id: int = 0
    database_url: str = "sqlite+aiosqlite:///data/bot_database.db"

    # Nested defaults
    defaults: Defaults = Field(default_factory=Defaults)

    # Settings priority:
    # 1. Environment variables (highest)
    # 2. .env file
    # 3. config.json (manually loaded if exists)
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


def load_config(path: str = "config.json") -> Config:
    json_data = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                json_data = json.load(f)
        except Exception as e:
            print(f"Warning: Could not read {path}: {e}")

    # Pydantic Settings will automatically pick up environment variables
    # We pass json_data to init, and env vars will override them if set.
    return Config(**json_data)


# Global instance
try:
    config = load_config()
except Exception as e:
    print(f"CRITICAL: Error loading configuration: {e}")
    # In some cases (like Docker build) we might want to continue or fail
    config = None

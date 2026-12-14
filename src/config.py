from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent / ".env"

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://postgres:postgres@participant-db:5432/participant_modul"
    base_url: str = "http://localhost:8090"

    model_config = SettingsConfigDict(env_file=ENV_FILE)

settings = Settings()
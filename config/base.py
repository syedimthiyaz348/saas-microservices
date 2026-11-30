import os
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Always points to saas-microservices/.env
ROOT_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ROOT_ENV_FILE)

def get_env(key: str, default: str | None = None, required: bool = False) -> str:
    value = os.getenv(key, default)
    if required and not value:
        raise ValueError(f"Missing required environment variable: {key}")
    return value

class BaseConfig:
    # Shared PostgreSQL server details
    DB_USER = get_env("DB_USER", "postgres")
    DB_PASSWORD = get_env("DB_PASSWORD", required=True)
    DB_HOST = get_env("DB_HOST", "localhost")
    DB_PORT = int(get_env("DB_PORT", "5432"))

    # Each service sets its own database name
    DB_NAME = ""

    @property
    def DATABASE_URL(self) -> str:
        if not self.DB_NAME:
            raise ValueError("DB_NAME must be set in your service config.")
        safe_password = quote_plus(self.DB_PASSWORD)
        return f"postgresql://{self.DB_USER}:{safe_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
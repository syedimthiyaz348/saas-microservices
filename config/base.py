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

value = get_env("data", None, False)
print(value)
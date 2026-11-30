from config.base import BaseConfig, get_env

class AuthConfig(BaseConfig):
    DB_NAME = "auth"
    SECRET_KEY = get_env("SECRET_KEY", required=True)
    ALGORITHM = get_env("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(get_env("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


settings = AuthConfig()
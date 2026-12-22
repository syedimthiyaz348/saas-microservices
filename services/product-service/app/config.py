from config.base import BaseConfig, get_env


class ProductConfig(BaseConfig):
    DB_NAME = "product"
    SECRET_KEY = get_env("SECRET_KEY", required=True)
    ALGORITHM = get_env("ALGORITHM", "HS256")


settings = ProductConfig()
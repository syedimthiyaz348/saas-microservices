from config.base import get_env

class GatewayConfig():
    SECRET_KEY = get_env("SECRET_KEY", required=True)
    ALGORITHM = get_env("ALGORITHM", "HS256")
    SERVICE_NAME = "gateway"
    AUTH_SERVICE_URL = get_env("AUTH_SERVICE_URL", "http://127.0.0.1:8000")

settings = GatewayConfig()


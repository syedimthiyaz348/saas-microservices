import httpx
import jwt
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings

app = FastAPI(title="SaaS Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routing table: first URL segment -> upstream microservice base URL
SERVICE_ROUTES = {
    "auth": settings.AUTH_SERVICE_URL,
    # Later, when you build product-service on :8001, just add:
    # "products": settings.PRODUCT_SERVICE_URL,
}

PUBLIC_PATHS = {
    "/auth/register",
    "/auth/login",
    "/auth/setPassword",
}

STRIPPED_HEADERS = {"host", "content-length", "x-user-id", "x-org-id", "x-profile"}


def verify_jwt(request: Request) -> dict:
    """Validate Bearer JWT from Authorization header and return decoded claims."""
    auth_header = request.headers.get("authorization", "")
    parts = auth_header.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid Authorization header",
        )

    token = parts[1].strip()
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def forward_request(
    target_url: str,
    request: Request,
    extra_headers: dict[str, str] | None = None,
) -> Response:
    headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in STRIPPED_HEADERS
    }
    if extra_headers:
        headers.update(extra_headers)

    body = await request.body()

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            upstream = await client.request(
                method=request.method,
                url=target_url,
                params=request.query_params,
                headers=headers,
                content=body,
            )
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Upstream service unavailable")

    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=upstream.headers.get("content-type"),
    )


@app.get("/")
def read_root():
    return {
        "service": settings.SERVICE_NAME,
        "status": "running",
        "routes": SERVICE_ROUTES,
    }


@app.api_route("/{service}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def gateway_proxy(service: str, path: str, request: Request):
    base_url = SERVICE_ROUTES.get(service)
    if not base_url:
        raise HTTPException(status_code=404, detail=f"Unknown service '{service}'")

    full_path = f"/{service}/{path}"
    extra_headers = None
    if full_path not in PUBLIC_PATHS:
        payload = verify_jwt(request)
        extra_headers = {
            "X-User-Id": str(payload.get("sub", "")),
            "X-Org-Id": str(payload.get("org_id", "")),
            "X-Profile": str(payload.get("profile", "")),
        }

    target_url = f"{base_url}{full_path}"
    return await forward_request(target_url, request, extra_headers=extra_headers)
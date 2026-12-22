from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models  # noqa: F401 (registers models with Base)
from app.database import Base, engine, get_db
from app.router import router as product_router

# Creates product-service tables in the 'product' database if they don't exist yet
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Product Microservice")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(product_router)


@app.get("/")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "service": "product-service",
        "status": "running",
        "database": "connected",
    }

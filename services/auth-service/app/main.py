from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import engine, Base, get_db
from app import models  # noqa: F401 (registers models with Base)
from app.router import router as auth_router, public_router

# Creates the 'organizations' and 'users' tables in auth_db if they don't exist yet
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Auth Microservice")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(public_router)


@app.get("/")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "service": "auth-service",
        "status": "running",
        "database": "connected"
    }
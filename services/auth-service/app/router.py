from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Organization, User
from app.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse
from app.security import hash_password, verify_password, create_access_token, decode_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer()


# 1. REGISTER: Create a new Organization + its first Admin User
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    # Check if email is already registered
    existing_user = db.query(User).filter(User.email == payload.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )

    # Create the Organization first
    org = Organization(name=payload.organization_name)
    db.add(org)
    db.flush()  # Generates org.id without finishing the transaction yet

    # Create the Admin User linked to that Organization
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role="admin",
        organization_id=org.id
    )
    db.add(user)
    db.commit()       # Saves both org and user together in one safe transaction
    db.refresh(user)  # Reloads user with its generated database ID

    return user


# 2. LOGIN: Verify credentials and return a JWT Token
@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # Pack the user's ID, org ID, and role inside the JWT token
    token = create_access_token(data={
        "sub": str(user.id),
        "org_id": user.organization_id,
        "role": user.role
    })

    return {"access_token": token, "token_type": "bearer"}


# 3. ME (Protected Route): Verify JWT and return the current user
@router.get("/me", response_model=UserResponse)
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    payload = decode_access_token(token)

    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return user
from pydantic.types import PaymentCardBrand
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Organisation, User
from app.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse, OrganisationResponse, OrganisationCreate
from app.security import hash_password, verify_password, create_access_token, decode_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer()


# 1. REGISTER: Create a new organisation + its first Admin User
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    # Check if email is already registered
    existing_user = db.query(User).filter(User.email == payload.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )

    org = db.query(Organisation).filter(Organisation.id == payload.organisation_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="organisation not found"
        )
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        organisation_id=payload.organisation_id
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
        "org_id": user.organisation_id,
        "role": user.role
    })

    return {"access_token": token, "token_type": "bearer"}

@router.post("/organisation", response_model= OrganisationResponse, status_code= status.HTTP_201_CREATED)
def create_organisation(payload: OrganisationCreate, db: Session = Depends(get_db)):
    clean_name = payload.name.strip()

    existing = db.query(Organisation).filter(Organisation.name == clean_name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="organisation with this name already exists",
        )

    org = Organisation(name=clean_name)
    db.add(org)
    db.commit()
    db.refresh(org)
    return org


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

@router.get("/organisations", response_model=list[OrganisationResponse])
def get_all_organisations(db: Session = Depends(get_db)):
    organisations = db.query(Organisation).all()
    return organisations


@router.get('/users', response_model= list[UserResponse])
def get_all_users(organisationId: int | None = None, db: Session = Depends(get_db) ):
    if(organisationId is None):
        return db.query(User).all()
    return db.query(User).filter(User.organisation_id == organisationId).all()

@router.get('/users/{userId}', response_model= UserResponse)
def get_all_users(userId: int, db: Session = Depends(get_db) ):
    return db.query(User).filter(User.id == userId).first()
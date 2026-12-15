from fastapi.openapi.utils import status_code_ranges
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Organisation, Profile, User
from app.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse, OrganisationResponse, OrganisationCreate
from app.security import hash_password, verify_password, create_access_token, decode_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer()


# 1. REGISTER (Onboarding): Create a new Organisation + default Profiles + its first Admin User
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.lower().strip()
    existing_user = db.query(User).filter(User.email == normalized_email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )

    clean_org_name = payload.organisation_name.strip()
    if len(clean_org_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Organisation name must be at least 2 characters"
        )
    if db.query(Organisation).filter(Organisation.organisation_name == clean_org_name).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Organisation with this name already exists"
        )

    hashed_pw = hash_password(payload.password)

    # 1. Create the Organisation
    org = Organisation(
        organisation_name=clean_org_name
    )
    db.add(org)
    db.flush()  # Generates org.id without finishing the transaction yet

    # 2. Seed default Profiles (admin, manager, staff) for this Organisation
    admin_profile = Profile(name="admin", organisation_id=org.id)
    manager_profile = Profile(name="manager", organisation_id=org.id)
    staff_profile = Profile(name="staff", organisation_id=org.id)
    db.add_all([admin_profile, manager_profile, staff_profile])
    db.flush()

    # 3. Create the first Admin User linked to that Organisation and admin Profile
    user = User(
        email=normalized_email,
        hashed_password=hashed_pw,
        organisation_id=org.id,
        profile_id=admin_profile.id,
    )
    db.add(user)
    db.commit()       # Saves org, profiles, and user together in one safe transaction
    db.refresh(user)  # Reloads user with its generated database ID

    return user


# 2. LOGIN: Verify credentials and return a JWT Token
@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == normalized_email).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # Pack the user's ID, org ID, and profile inside the JWT token
    token = create_access_token(data={
        "sub": str(user.id),
        "org_id": user.organisation_id,
        "profile": user.profile.name
    })

    return {"access_token": token, "token_type": "bearer"}

@router.post("/organisation", response_model=OrganisationResponse, status_code=status.HTTP_201_CREATED)
def create_organisation(payload: OrganisationCreate, db: Session = Depends(get_db)):
    clean_name = payload.organisation_name.strip()
    normalized_email = payload.email.lower().strip()

    if db.query(Organisation).filter(Organisation.organisation_name == clean_name).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="organisation with this name already exists",
        )
    if db.query(Organisation).filter(Organisation.email == normalized_email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="organisation email is already registered",
        )

    org = Organisation(
        organisation_name=clean_name,
        email=normalized_email,
        hashed_password=hash_password(payload.password),
    )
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

@router.delete("/organisation/{organisationId}", status_code=status.HTTP_200_OK)
def deleteOrganisation(organisationId: int, db: Session = Depends(get_db)):
    org = db.query(Organisation).filter(Organisation.id == organisationId).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    db.query(User).filter(User.organisation_id == organisationId).delete()
    db.query(Profile).filter(Profile.organisation_id == organisationId).delete()
    db.delete(org)
    db.commit()

    return {"detail": f"Organisation {org.organisation_name} deleted"}

@router.put("/inactive/{userId}", status_code= status.HTTP_200_OK)
def inactive(userId : int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == userId).first()
    if not user:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = "User not found",
        )
    user.is_active = False
    db.commit()
    db.refresh(user)
    return {"detail": f"user with email {user.email} is now inactive"}

@router.put("/active/{userId}", status_code= status.HTTP_200_OK)
def inactive(userId : int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == userId).first()
    if not user:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = "User not found",
        )
    user.is_active = True
    db.commit()
    db.refresh(user)
    return {"detail": f"user with email {user.email} is now active"}
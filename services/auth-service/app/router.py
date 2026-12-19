from unicodedata import name
from fastapi.openapi.utils import status_code_ranges
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Organisation, Profile, User
from app.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse, OrganisationResponse, UserInvite, SetPassword, ResetPasswordRequest
from app.security import hash_password, verify_password, create_access_token, decode_access_token, get_current_user


public_router = APIRouter(prefix="/auth", tags=["Authentication"])
router = APIRouter(prefix="/auth", tags=["Authentication"], dependencies=[Depends(get_current_user)])
bearer_scheme = HTTPBearer()


# 1. REGISTER (Onboarding): Create a new Organisation + default Profiles + its first Admin User
@public_router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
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
        name=payload.name.strip(),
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
@public_router.post("/login", response_model=TokenResponse)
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

@public_router.put("/setPassword", status_code= status.HTTP_200_OK)
def set_password(payload: SetPassword, db: Session = Depends(get_db)):
    set_password_email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == set_password_email).first()

    if not user:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail=f"User with email {set_password_email} doesn't exists"
        )

    new_hashed_password = hash_password(payload.newPassword)
    user.hashed_password = new_hashed_password
    db.commit()
    db.refresh(user)
    return {"detail" : "Password set successfully"}


# 3. ME (Protected Route): Verify JWT and return the current user
@router.get("/me", response_model=UserResponse)
def get_me(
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
def get_user_by_id(userId: int, db: Session = Depends(get_db) ):
    user = db.query(User).filter(User.id == userId).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user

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
def inactive_user(userId : int, db: Session = Depends(get_db)):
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
def activate_user(userId : int, db: Session = Depends(get_db)):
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

@router.post("/userInvite", status_code=status.HTTP_201_CREATED)
def user_invite(payload : UserInvite, db: Session = Depends(get_db)):
    user_email = payload.email.lower().strip()
    existed_user = db.query(User).filter(User.email == user_email).first()
    org_not_available = db.query(Organisation).filter(Organisation.id == payload.organisation_id).first()
    profile_available = db.query(Profile).filter(Profile.id == payload.profile_id, Profile.organisation_id == payload.organisation_id,).first()
    if not org_not_available:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail="Organisation not exists"
        )
    if not profile_available:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail = "Profile not exists"
        )
    if existed_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )
    user_password = payload.password
    if not user_password:
        user_password = "User@123456"
    hashed_pwd = hash_password(user_password)
    user = User(
        name=payload.name.strip(),
        email=user_email,
        hashed_password=hashed_pwd,
        organisation_id=payload.organisation_id,
        profile_id=payload.profile_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"detail" : f"{user.name} with {user.email} invited successfully"}


@router.put("/resetPassword", status_code=status.HTTP_201_CREATED)
def resetPassword(payload : ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(payload.email == User.email).first()
    if not user :
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail=f"User with email {payload.email} doesn't exists"
        )
    if not verify_password(payload.oldPassword, user.hashed_password):
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Old password is Incorrect"
        )
    hashing_newPassword = hash_password(payload.newPassword)
    user.hashed_password = hashing_newPassword
    db.commit()
    db.refresh(user)
    return {"detail" : "Password changed successfully"}






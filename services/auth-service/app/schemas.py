from unicodedata import name
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


# What the client sends when signing up a new company + admin user (Onboarding)
class RegisterRequest(BaseModel):
    organisation_name: str = Field(min_length=2, max_length=100)
    name : str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


# What the client sends when logging in
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# What our API sends back after a successful login
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class OrganisationCreate(BaseModel):
    organisation_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class OrganisationResponse(BaseModel):
    id: int
    organisation_name: str
    created_at: datetime

    model_config = {"from_attributes": True}



class ProfileResponse(BaseModel):
    id: int
    name: str
    organisation_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# What our API sends back when returning user info (notice: NO hashed_password!)
class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    profile: ProfileResponse
    organisation : OrganisationResponse

    model_config = {"from_attributes": True}

class UserInvite(BaseModel):
    organisation_id: int
    profile_id : int
    name : str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str | None = None

    model_config = {"from_attributes": True}

class SetPassword(BaseModel):
    email: EmailStr
    newPassword: str

    model_config = {"from_attributes": True}

class ResetPasswordRequest(BaseModel):
    email : EmailStr
    oldPassword : str
    newPassword : str

    model_config = {"from_attributes": True}
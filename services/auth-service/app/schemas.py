from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


# What the client sends when signing up a new company + admin user
class RegisterRequest(BaseModel):
    organisation_id: int
    email: EmailStr
    password: str
    role : str = "admin"


# What the client sends when logging in
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# What our API sends back after a successful login
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class OrganisationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)

class OrganisationResponse(BaseModel):
    id : int
    name : str
    created_at : datetime

    model_config = {"from_attributes": True}



# What our API sends back when returning user info (notice: NO hashed_password!)
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: str
    organisation_id: int

    model_config = {"from_attributes": True}
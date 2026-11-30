from pydantic import BaseModel, EmailStr


# What the client sends when signing up a new company + admin user
class RegisterRequest(BaseModel):
    organization_name: str
    email: EmailStr
    password: str


# What the client sends when logging in
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# What our API sends back after a successful login
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# What our API sends back when returning user info (notice: NO hashed_password!)
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: str
    organization_id: int

    model_config = {"from_attributes": True}
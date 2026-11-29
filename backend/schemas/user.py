from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional
from datetime import datetime
from ..utils import Role

class UserCreate(BaseModel):
    full_name: str
    username: str
    email: EmailStr
    password: str
    signup_type: str
    team_name: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    username: str
    email: EmailStr
    team_id: int
    solo_team_id: int
    created_at: datetime
    role: Role

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    username: Optional[str] = None

class UserVerify(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = None
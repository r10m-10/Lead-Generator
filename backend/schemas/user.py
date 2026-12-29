from pydantic import BaseModel, EmailStr, ConfigDict, StringConstraints, BeforeValidator, AfterValidator
from typing import Optional, Annotated
from datetime import datetime
from ..utils import Role
from .team import TeamName, Timezone

def clean_username(uname):
    if isinstance(uname, str):
        return uname.strip().lower()
    return uname

Username = Annotated[
    str,
    StringConstraints(
        min_length=3,
        max_length=15,
        pattern=r"^[a-z0-9](?:[a-z0-9._-]*[a-z0-9])?$"
    ),
    BeforeValidator(clean_username)
]

FullName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100
    )
]

Password = Annotated[
    str,
    StringConstraints(
        min_length=8,
        max_length=128
    )
]

class UserCreate(BaseModel):
    full_name: FullName
    username: Username
    email: EmailStr
    password: Password
    team_name: TeamName
    timezone: Timezone = "UTC"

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
    full_name: Optional[FullName] = None
    username: Optional[Username] = None

class UserVerify(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[Username] = None

class UpdatePassword(BaseModel):
    old_password: str
    new_password: Password

class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime
    expires_at: datetime
    device_label: Optional[str] = None
    ip_address: Optional[str] = None
    is_current: bool
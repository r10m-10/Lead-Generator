from pydantic import BaseModel, EmailStr, ConfigDict, StringConstraints, BeforeValidator, AfterValidator
from typing import Optional, Annotated
from datetime import datetime
from ..utils import Role

def clean_teamname(team_name):
    if isinstance(team_name, str):
        return " ".join(team_name.split())
    return team_name

TeamName = Annotated[
    str,
    StringConstraints(
        min_length=1,
        max_length=100,
    ),
    BeforeValidator(clean_teamname)
]

class CreateTeam(BaseModel):
    team_name: TeamName
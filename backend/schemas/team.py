from pydantic import BaseModel, StringConstraints, BeforeValidator
from typing import Optional, Annotated, Literal
import zoneinfo
from ..utils import JoinStatus


def clean_teamname(team_name):
    if isinstance(team_name, str):
        return " ".join(team_name.split())
    return team_name

def resolve_timezone(tz):
    if isinstance(tz, str) and tz in zoneinfo.available_timezones():
        return tz
    return None

TeamName = Annotated[
    str,
    StringConstraints(
        min_length=1,
        max_length=100,
    ),
    BeforeValidator(clean_teamname)
]

Timezone = Annotated[
    Optional[str],
    BeforeValidator(resolve_timezone)
]

class TeamCreate(BaseModel):
    team_name: TeamName
    timezone: Timezone = None

class TeamUpdate(BaseModel):
    team_name: Optional[TeamName] = None
    timezone: Timezone = None

class SetStatus(BaseModel):
    status: Literal[JoinStatus.ACCEPTED, JoinStatus.REJECTED]
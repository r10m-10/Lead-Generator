from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..models.team import Team
from ..models.membership import Membership
from ..schemas.team import CreateTeam
from ..auth_utils import get_current_user
from ..security import hash_password, verify_password
from datetime import datetime, timezone
from ..utils import MAX_TEAMS

team_router = APIRouter()

@team_router.post("/teams")
def create_team(payload: CreateTeam, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    db.execute()

    new_team = Team(name=payload.name)
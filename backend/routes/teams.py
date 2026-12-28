from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..models.team import Team
from ..models.membership import Membership
from ..schemas.team import CreateTeam
from ..auth_utils import get_current_user
from ..security import hash_password, verify_password
from datetime import datetime, timezone
from ..utils import MAX_TEAMS, Role

team_router = APIRouter()

@team_router.post("/teams")
def create_team(payload: CreateTeam, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    num_teams = db.execute(select(func.count(Membership.user_id)).where(Membership.user_id == current_user.id)).scalar_one()

    if num_teams == MAX_TEAMS:
        raise HTTPException(status_code=409, detail="Max amount of memberships reached")

    new_team = Team(team_name=payload.team_name)
    db.add(new_team)
    db.flush()

    new_membership = Membership(user_id= current_user.id,
                                team_id= new_team.id,
                                role= Role.BOSS)
    db.add(new_membership)

    db.commit()

    return {"success": True}
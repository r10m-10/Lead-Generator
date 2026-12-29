from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..models.team import Team
from ..models.membership import Membership
from ..schemas.team import TeamCreate
from ..auth_utils import get_current_user
from ..security import hash_password, verify_password
from datetime import datetime, timezone
from ..utils import MAX_TEAMS, Role

team_router = APIRouter()

@team_router.post("/teams")
def create_team(payload: TeamCreate, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    num_teams = db.execute(select(func.count(Membership.user_id)).where(Membership.user_id == current_user.id)).scalar_one()

    if num_teams >= MAX_TEAMS:
        raise HTTPException(status_code=409, detail="Max amount of memberships reached")

    new_team = Team(team_name=payload.team_name)
    db.add(new_team)
    db.flush()

    new_membership = Membership(user_id= current_user.id,
                                team_id= new_team.id,
                                role= Role.BOSS)
    db.add(new_membership)

    db.commit()

    return {"success": True, "team_id": new_team.id}

@team_router.get("/teams")
def get_teams(current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    n_members = select(Membership.team_id, func.count(Membership.id).label("total_members")).group_by(Membership.team_id).subquery()

    query = select(Team.id,
                   Team.team_name,
                   Team.timezone,
                   Team.created_at,
                   Membership.role,
                   Membership.joined_at,
                   func.coalesce(n_members.c.total_members, 0).label("total_members")).join(Membership, Membership.team_id == Team.id).outerjoin(n_members, n_members.c.team_id == Team.id).where(Membership.user_id == current_user.id).order_by(Membership.joined_at.desc())
    teams = db.execute(query).mappings().all()

    return teams
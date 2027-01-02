from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete, func, update
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.team import Team
from ..models.membership import Membership
from ..models.user import User
from ..models.lead import Lead
from ..models.join_requests import JoinRequest
from ..schemas.team import TeamCreate, TeamUpdate, SetStatus
from ..auth_utils import get_current_user
from ..utils import MAX_TEAMS, Role, JoinStatus

team_router = APIRouter()

@team_router.post("/teams")
def create_team(payload: TeamCreate, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    num_teams = db.execute(select(func.count(Membership.user_id)).where(Membership.user_id == current_user.id)).scalar_one()

    if num_teams >= MAX_TEAMS:
        raise HTTPException(status_code=409, detail="Max amount of memberships reached")

    new_team = Team(team_name=payload.team_name,
                    timezone=payload.timezone or "UTC")
    db.add(new_team)
    db.flush()

    current_user.team_id = new_team.id

    new_membership = Membership(user_id= current_user.id,
                                team_id= new_team.id,
                                role= Role.BOSS)
    db.add(new_membership)

    db.commit()

    return {"success": True, "team_id": new_team.id}

@team_router.get("/teams")
def get_teams(current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    n_members = select(Membership.team_id, func.count(Membership.id).label("total_members")).group_by(Membership.team_id).subquery()
    fl = (Team.id == current_user.team_id).label("is_current")
    query = select(Team.id,
                   Team.team_name,
                   Team.timezone,
                   Team.created_at,
                   Membership.role,
                   Membership.joined_at,
                   n_members.c.total_members,
                   fl).join(Membership, Membership.team_id == Team.id).join(n_members, n_members.c.team_id == Team.id).where(Membership.user_id == current_user.id).order_by(fl.desc(), Membership.joined_at.desc())
    teams = db.execute(query).mappings().all()

    return teams

@team_router.patch("/teams/{team_id}/switch")
def switch_team(team_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Membership).where(Membership.user_id == current_user.id, Membership.team_id == team_id)
    membership = db.execute(query).scalar_one_or_none()

    if membership is None:
        raise HTTPException(status_code=403, detail="No membership in team")

    current_user.team_id = team_id

    db.commit()

    return {"success": True}

@team_router.patch("/teams/{team_id}")
def update_team(team_id: int, payload: TeamUpdate, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Membership.role).where(Membership.user_id == current_user.id, Membership.team_id == team_id)
    role = db.execute(query).scalar_one_or_none()

    if role is None:
        raise HTTPException(status_code=403, detail="No membership in team")

    if role != Role.BOSS:
        raise HTTPException(status_code=403, detail="Need to be the manager to update team")

    query = select(Team).where(Team.id == team_id)
    team = db.execute(query).scalar_one_or_none()

    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")

    if payload.team_name is not None:
        team.team_name = payload.team_name

    if payload.timezone is not None:
        team.timezone = payload.timezone

    db.commit()

    return {"success": True}

@team_router.get("/teams/{team_id}/members")
def get_members(team_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Membership).where(Membership.user_id == current_user.id, Membership.team_id == team_id)
    membership = db.execute(query).scalar_one_or_none()

    if membership is None:
        raise HTTPException(status_code=403, detail="No membership in team")

    query = select(User.id,
                   User.full_name,
                   User.username,
                   Membership.role,
                   Membership.joined_at).join(Membership, Membership.user_id == User.id).where(Membership.team_id == team_id).order_by(Membership.role, User.username)
    members = db.execute(query).mappings().all()

    return members

@team_router.delete("/teams/{team_id}/members/{user_id}")
def delete_member(team_id: int, user_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Membership).where(Membership.user_id == current_user.id, Membership.team_id == team_id)
    member = db.execute(query).scalar_one_or_none()

    if member is None:
        raise HTTPException(status_code=403, detail="No membership in team")

    if member.user_id == user_id:
        if current_user.solo_team_id == team_id:
            raise HTTPException(status_code=409, detail="Cannot remove from this team")

        if member.role == Role.BOSS:
            n_boss = db.execute(select(func.count(Membership.role)).where(Membership.team_id == team_id, Membership.role == Role.BOSS)).scalar()

            if n_boss <= 1:
                raise HTTPException(status_code=409, detail="Team should have more than one manager")
        
        user = current_user
    else:
        if member.role != Role.BOSS:
            raise HTTPException(status_code=403, detail="Need to be manager to remove user")

        query = select(Membership).where(Membership.user_id == user_id, Membership.team_id == team_id)
        t_member = db.execute(query).scalar_one_or_none()

        if t_member is None:
            raise HTTPException(status_code=404, detail="User not in team")

        query = select(User).where(User.id == t_member.user_id)
        user = db.execute(query).scalar_one_or_none()

        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        if user.solo_team_id == team_id:
            raise HTTPException(status_code=409, detail="Cannot remove from this team")

    if user.team_id == team_id:
        user.team_id = user.solo_team_id

    db.execute(update(Lead).where(Lead.team_id == team_id, Lead.assigned_to == user.id, Lead.completed == False).values(assigned_to=None, claimed_at=None))

    db.execute(delete(Membership).where(Membership.user_id == user_id, Membership.team_id == team_id))

    db.execute(delete(JoinRequest).where(JoinRequest.user_id == user_id, JoinRequest.team_id == team_id))

    db.commit()

    return {"success": True}

@team_router.post("/join/{code}")
def join_request(code: str, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    team = db.execute(select(Team).where(Team.code == code)).scalar_one_or_none()
    if team is None:
        raise HTTPException(status_code=404, detail="Invalid code")

    membership = db.execute(select(Membership).where(Membership.user_id == current_user.id, Membership.team_id == team.id)).scalar_one_or_none()
    if membership is not None:
        raise HTTPException(status_code=409, detail="Already in team")

    req = db.execute(select(JoinRequest).where(JoinRequest.user_id == current_user.id, JoinRequest.team_id == team.id)).scalar_one_or_none()
    if req is not None:
        raise HTTPException(status_code=409, detail="Requested already")

    new_req = JoinRequest(user_id= current_user.id,
                          team_id= team.id)
    db.add(new_req)
    db.commit()

    return {"success": True}

@team_router.get("/teams/{team_id}/requests")
def get_requests(team_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    membership = db.execute(select(Membership).where(Membership.user_id == current_user.id, Membership.team_id == team_id)).scalar_one_or_none()

    if membership is None:
        raise HTTPException(status_code=403, detail="No membership in team")

    if membership.role != Role.BOSS:
        raise HTTPException(status_code=403, detail="Need to be manager to view requests")

    query = select(JoinRequest.id,
                   JoinRequest.user_id,
                   User.username,
                   User.full_name,
                   JoinRequest.status,
                   JoinRequest.team_id,
                   JoinRequest.created_at).join(User, JoinRequest.user_id == User.id).where(JoinRequest.team_id == team_id).order_by(JoinRequest.created_at.desc())
    req = db.execute(query).mappings().all()

    return req

@team_router.patch("/teams/{team_id}/requests/{request_id}")
def set_status(team_id: int, request_id: int, payload: SetStatus, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    membership = db.execute(select(Membership).where(Membership.user_id == current_user.id, Membership.team_id == team_id)).scalar_one_or_none()

    if membership is None:
        raise HTTPException(status_code=403, detail="No membership in team")

    if membership.role != Role.BOSS:
        raise HTTPException(status_code=403, detail="Need to be manager to set status")

    req = db.execute(select(JoinRequest).where(JoinRequest.id == request_id, JoinRequest.team_id == team_id)).scalar_one_or_none()

    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    if req.status != JoinStatus.PENDING:
        raise HTTPException(status_code=409, detail="Status already set")

    req.status = payload.status

    if payload.status == JoinStatus.ACCEPTED:
        num_teams = db.execute(select(func.count(Membership.user_id)).where(Membership.user_id == req.user_id)).scalar_one()
        
        if num_teams >= MAX_TEAMS:
            raise HTTPException(status_code=409, detail="User reached max memberships")
        
        new_membership = Membership(user_id= req.user_id,
                                    team_id= team_id,
                                    role= Role.EMPLOYEE)
        db.add(new_membership)

    db.commit()

    return {"success": True}
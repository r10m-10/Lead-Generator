from fastapi import APIRouter, Depends, HTTPException, Response, Request, Cookie
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas.user import UserCreate, UserLogin, UserVerify
from ..models.team import Team
from ..models.user import User
from ..models.membership import Membership
from ..models.auth_session import AuthSession
from ..security import hash_password, verify_password
from ..auth_utils import create_access_token, TOKEN_LIFETIME_DAYS, COOKIE_SECURE, create_auth_session, decode_token
from ..utils import Role
from typing import Optional

auth_router = APIRouter()

@auth_router.post("/users")
def create_user(request: Request, response: Response, payload: UserCreate, db: Session = Depends(get_db)):

    query = select(User).where(User.email == payload.email)
    existing_user = db.execute(query).scalar_one_or_none()

    if existing_user is not None:
        raise HTTPException(status_code=400, detail="Account already exists")

    if payload.team_name is not None:
        new_team = Team(team_name= payload.team_name)
    else:
        new_team = Team(team_name= f"{payload.username}'s Team")
    db.add(new_team)
    db.flush()

    hashed_password = hash_password(payload.password)

    new_user = User(full_name= payload.full_name,
                    username= payload.username,
                    email= payload.email,
                    hashed_password= hashed_password,
                    team_id= new_team.id,
                    solo_team_id= new_team.id)
    db.add(new_user)
    db.flush()

    new_membership = Membership(user_id= new_user.id,
                                team_id= new_team.id,
                                role= Role.BOSS)
    db.add(new_membership)
    db.commit()

    auth_session = create_auth_session(new_user.id, request, db)

    token = create_access_token(new_user.id, auth_session.id, auth_session.expires_at)

    response.set_cookie(key="access_token", value=token, httponly=True, samesite="lax", path="/", max_age=TOKEN_LIFETIME_DAYS * 24 * 60 * 60, secure=COOKIE_SECURE)

    return {"team_name": new_team.team_name, 
            "username": new_user.username}

@auth_router.post("/users/verify")
def verify(payload: UserVerify, db: Session = Depends(get_db)):

    result = {}

    if payload.email is not None:
        query = select(User).where(User.email == payload.email)
        email_taken = db.execute(query).scalar_one_or_none()

        if email_taken is not None:
            raise HTTPException(status_code=400, detail="Email taken")

        result["email"] = True

    if payload.username is not None:
        query = select(User).where(User.username == payload.username)
        username_taken = db.execute(query).scalar_one_or_none()

        if username_taken is not None:
            raise HTTPException(status_code=400, detail="Username taken")

        result["username"] = True

    return result

@auth_router.post("/login")
def login(request: Request, response: Response, payload: UserLogin, db: Session = Depends(get_db)):

    query = select(User).where(User.email == payload.email)
    found_user = db.execute(query).scalar_one_or_none()

    if found_user is None:
        raise HTTPException(status_code=400, detail="Incorrect email or password")

    if verify_password(payload.password, found_user.hashed_password) == False:
        raise HTTPException(status_code=400, detail="Incorrect email or password")

    query = select(Team).where(Team.id == found_user.team_id)
    team = db.execute(query).scalar_one_or_none()

    auth_session = create_auth_session(found_user.id, request, db)

    token = create_access_token(found_user.id, auth_session.id, auth_session.expires_at)

    response.set_cookie(key="access_token", value=token, httponly=True, samesite="lax", path="/", max_age=TOKEN_LIFETIME_DAYS * 24 * 60 * 60, secure=COOKIE_SECURE)

    return {"team_name": team.team_name, 
            "username": found_user.username}

@auth_router.post("/logout")
def logout(response: Response, db: Session = Depends(get_db), access_token: Optional[str] = Cookie(default=None)):

    response.delete_cookie(key="access_token", httponly=True, samesite="lax", path="/", secure=COOKIE_SECURE)

    if access_token is not None:
        try:
            session_id = decode_token(access_token).get("sid")
            db.execute(delete(AuthSession).where(AuthSession.id == session_id))
            db.commit()
        except HTTPException:
            pass

    return {"success": True}
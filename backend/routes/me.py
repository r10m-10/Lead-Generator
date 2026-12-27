from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..models.user import User
from ..models.auth_session import AuthSession
from ..schemas.user import UserOut, UserUpdate, UpdatePassword, SessionOut
from ..auth_utils import get_current_user
from ..security import hash_password, verify_password
from datetime import datetime, timezone

me_router = APIRouter()

@me_router.get("/me", response_model=UserOut)
def get_me(current_user = Depends(get_current_user)):

    return current_user

@me_router.patch("/me")
def update_me(payload: UserUpdate, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    if payload.username is not None:

        query = select(User).where(User.username == payload.username, User.id != current_user.id)
        username_taken = db.execute(query).scalar_one_or_none()

        if username_taken is not None:
            raise HTTPException(status_code=400, detail="Username taken")

        current_user.username = payload.username

    if payload.full_name is not None:

        current_user.full_name = payload.full_name

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Username taken")

    return {"success": True}

@me_router.patch("/me/password")
def update_password(payload: UpdatePassword, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    if verify_password(payload.old_password, current_user.hashed_password) == False:
        raise HTTPException(status_code=400, detail="Incorrect password")

    if payload.new_password == payload.old_password:
        raise HTTPException(status_code=400, detail="New password same as old")

    current_user.hashed_password = hash_password(payload.new_password)

    db.execute(delete(AuthSession).where(AuthSession.id != current_user.session_id, AuthSession.user_id == current_user.id))

    db.commit()

    return {"success": True}

@me_router.get("/me/sessions", response_model=list[SessionOut])
def get_sessions(current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(AuthSession).where(AuthSession.user_id == current_user.id, 
                                      AuthSession.expires_at > datetime.now(timezone.utc)).order_by(AuthSession.created_at.desc())
    sessions = db.execute(query).scalars().all()

    for i in sessions:
        i.is_current = True if i.id == current_user.session_id else False

    return sessions

@me_router.delete("/me/sessions/{session_id}")
def delete_session(session_id: str, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    if session_id == current_user.session_id:
        raise HTTPException(status_code=400, detail="Use /logout")

    ses = db.execute(delete(AuthSession).where(AuthSession.id == session_id, AuthSession.user_id == current_user.id))

    if ses.rowcount == 0:
        raise HTTPException(status_code=404, detail="Session not found")

    db.commit()

    return {"success": True}

@me_router.delete("/me/sessions")
def delete_all_sessions(current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    db.execute(delete(AuthSession).where(AuthSession.id != current_user.session_id, AuthSession.user_id == current_user.id))
    db.commit()

    return {"success": True}
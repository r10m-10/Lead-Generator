from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, exists
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import json
from datetime import datetime, timezone
from starlette.concurrency import run_in_threadpool
from ..database import get_db
from ..models.lead import Lead
from ..models.lead_batch import LeadBatch
from ..models.call_record import CallRecord
from ..models.membership import Membership
from ..models.user import User
from ..schemas.lead import LeadsRequest, LeadLog
from ..schemas.user import UserOut, UserUpdate, UpdatePassword
from ..auth_utils import get_current_user
from scraper.scraper import scraper
from ..dependencies import get_browser
import time
from ..utils import Role
from ..security import hash_password, verify_password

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

    db.commit()

    return {"success": True}
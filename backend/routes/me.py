from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, exists
from sqlalchemy.orm import Session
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
from ..schemas.user import UserOut, UserUpdate
from ..auth_utils import get_current_user
from scraper.scraper import scraper
from ..dependencies import get_browser
import time
from ..utils import Role

me_router = APIRouter()

@me_router.get("/me", response_model=UserOut)
def get_me(current_user = Depends(get_current_user)):

    return current_user

@me_router.patch("/me")
def update_me(payload: UserUpdate, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(User).where(User.id == current_user.id)
    user = db.execute(query).scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.username is not None:

        if user.username == payload.username:
            raise HTTPException(status_code=400, detail="Username taken")

        user.username = payload.username

        db.commit()

    if payload.full_name is not None:

        user.full_name = payload.full_name

        db.commit()

    return {"success": True}
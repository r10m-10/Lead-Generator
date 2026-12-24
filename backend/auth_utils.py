import jwt
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Cookie
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import get_db
from .models.user import User
from .models.membership import Membership
from typing import Optional
import os

TOKEN_LIFETIME_DAYS = 30
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false") == "true"

def create_access_token(user_id, session_id):
    expire = datetime.now(timezone.utc) + timedelta(days=TOKEN_LIFETIME_DAYS)
    payload = {
        "user_id": user_id,
        "sid":session_id,
        "exp": expire
    }
    secret_key = os.getenv("SECRET_KEY")

    token = jwt.encode(payload, secret_key, algorithm="HS256")

    return token

def decode_token(access_token):
    secret_key = os.getenv("SECRET_KEY")
    payload = jwt.decode(access_token, secret_key, algorithms=["HS256"])
    return payload

def get_current_user(access_token: Optional[str] = Cookie(default=None), db: Session = Depends(get_db)):

    if access_token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        user_id = decode_token(access_token)["user_id"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

    query = select(User).where(User.id == user_id)
    user = db.execute(query).scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=401, detail="User does not exist")

    query = select(Membership).where(Membership.user_id == user.id, Membership.team_id == user.team_id)
    membership = db.execute(query).scalar_one_or_none()

    if membership is None:
        raise HTTPException(status_code=401, detail="No membership in team")

    user.role = membership.role

    return user
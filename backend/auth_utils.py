import jwt
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Cookie, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import get_db
from .models.user import User
from .models.membership import Membership
from .models.auth_session import AuthSession
from typing import Optional
import os
import secrets

TOKEN_LIFETIME_DAYS = 30
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false") == "true"

def create_access_token(user_id, session_id, expire):
    payload = {
        "uid": user_id,
        "sid":session_id,
        "exp": expire
    }
    secret_key = os.getenv("SECRET_KEY")

    token = jwt.encode(payload, secret_key, algorithm="HS256")

    return token

def decode_token(access_token):
    try:
        secret_key = os.getenv("SECRET_KEY")
        payload = jwt.decode(access_token, secret_key, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def get_current_user(access_token: Optional[str] = Cookie(default=None), db: Session = Depends(get_db)):

    if access_token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = decode_token(access_token)

    user_id = token.get("uid")
    session_id = token.get("sid")

    if user_id is None or session_id is None:
        raise HTTPException(status_code=401, detail="Session expired")

    query = select(AuthSession).where(AuthSession.id == session_id, 
                                    AuthSession.user_id == user_id, 
                                    AuthSession.expires_at > datetime.now(timezone.utc))
    session = db.execute(query).scalar_one_or_none()

    if session is None:
        raise HTTPException(status_code=401, detail="Session expired")
    
    query = select(User).where(User.id == user_id)
    user = db.execute(query).scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=401, detail="User does not exist")

    query = select(Membership).where(Membership.user_id == user.id, Membership.team_id == user.team_id)
    membership = db.execute(query).scalar_one_or_none()

    if membership is None:
        raise HTTPException(status_code=403, detail="No membership in team")

    user.role = membership.role
    user.session_id = session_id

    return user

def create_auth_session(user_id, request: Request, db: Session):

    raw = request.headers.get("user-agent")
    device = raw[:255] if raw is not None else None

    client = request.client
    ip_addr = None if client is None else client.host

    new_auth_session = AuthSession(id=secrets.token_urlsafe(32),
                                   user_id=user_id,
                                   expires_at=datetime.now(timezone.utc) + timedelta(days=TOKEN_LIFETIME_DAYS),
                                   device_label=device,
                                   ip_address=ip_addr)
    db.add(new_auth_session)
    db.commit()

    return new_auth_session
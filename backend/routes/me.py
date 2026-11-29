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
from ..schemas.lead import LeadsRequest, LeadLog
from ..auth_utils import get_current_user
from scraper.scraper import scraper
from ..dependencies import get_browser
import time
from ..utils import Role

me_router = APIRouter()


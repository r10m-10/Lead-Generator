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

lead_router = APIRouter()

@lead_router.get("/leads")
def get_leads(current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    if current_user.role == Role.BOSS:
        query = select(Lead).where(Lead.team_id == current_user.team_id)
    else:
        batches = select(LeadBatch.id).where(LeadBatch.published == True, LeadBatch.team_id == current_user.team_id)
        query = select(Lead).where(Lead.batch_id.in_(batches), Lead.team_id == current_user.team_id)

    leads = db.execute(query).scalars().all()

    return {"success": True, "leads": leads}

@lead_router.get("/leads/{lead_id}")
def get_lead(lead_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    if current_user.role == Role.BOSS:
        query = select(Lead).where(Lead.id == lead_id, Lead.team_id == current_user.team_id)
    else:
        batches = select(LeadBatch.id).where(LeadBatch.published == True, LeadBatch.team_id == current_user.team_id)
        query = select(Lead).where(Lead.batch_id.in_(batches), Lead.id == lead_id, Lead.team_id == current_user.team_id)

    lead = db.execute(query).scalar_one_or_none()

    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    return {"success": True, "lead": lead}

@lead_router.post("/leads/generate")
async def generate_leads(payload: LeadsRequest, current_user = Depends(get_current_user), db: Session = Depends(get_db), browser = Depends(get_browser)):

    if current_user.role != Role.BOSS:
        raise HTTPException(status_code=403, detail="Need to be the manager to generate leads for this team")

    query = select(Lead.place_id).where(Lead.team_id == current_user.team_id)
    before = await run_in_threadpool(lambda: set(db.execute(query).scalars()))

    added = set()

    status = {}
    
    for idx, batch in enumerate(payload.batches):

        start_time = time.perf_counter()
        scraped = await scraper(browser, batch.query, batch.n_leads, before.union(added))
        end_time = time.perf_counter()

        if scraped["error"]:
            raise HTTPException(status_code=400, detail=scraped["error"])

        new_batch = LeadBatch(team_id= current_user.team_id,
                              query= batch.query)
        db.add(new_batch)
        db.flush()

        new_leads = nam_c = web_c = addr_c = phno_c = tot_changes = 0

        for i in scraped["leads"]:

            pid = i["place_id"]

            if pid in added:
                continue

            if pid in before:
                query = select(Lead).where(Lead.place_id == i["place_id"], Lead.team_id == current_user.team_id)
                lead = await run_in_threadpool(lambda: db.execute(query).scalar_one())

                changes = json.loads(lead.changes) if lead.changes else []
                changed = False
                new_changes = {}

                if lead.name != i["name"] and i["name"] is not None:
                    new_changes["name"] =  {"old": lead.name, "new": i["name"]}
                    lead.flag = changed = True
                    nam_c += 1
                    lead.name = i["name"]

                if lead.website != i["website"] and i["website"] is not None:
                    new_changes["website"] =  {"old": lead.website, "new": i["website"]}
                    lead.flag = changed = True
                    web_c += 1
                    lead.website = i["website"]

                if lead.address != i["address"] and i["address"] is not None:
                    new_changes["address"] =  {"old": lead.address, "new": i["address"]}
                    lead.flag = changed = True
                    addr_c += 1
                    lead.address = i["address"]

                if lead.phone_number != i["phone_number"] and i["phone_number"] is not None:
                    new_changes["phone_number"] =  {"old": lead.phone_number, "new": i["phone_number"]}
                    lead.flag = changed = True
                    phno_c += 1
                    lead.phone_number = i["phone_number"]

                if lead.rating != i["rating"]:
                    lead.rating = i["rating"]

                if changed is True:
                    tot_changes += 1
                    new_changes["time"] = datetime.now(timezone.utc).isoformat()
                    changes.append(new_changes)
                    lead.changes = json.dumps(changes)
            else:
                new_leads += 1
                added.add(pid)
                new_lead = Lead(batch_id = new_batch.id,
                                team_id= current_user.team_id,
                                place_id = i["place_id"],
                                name= i["name"],
                                phone_number= i["phone_number"],
                                website= i["website"],
                                address= i["address"],
                                rating= i["rating"])
                db.add(new_lead)
        
        if new_leads == 0:
            db.delete(new_batch)

        status[idx] = {"success": True,
                       "time": end_time-start_time,
                       "new_leads": new_leads,
                       "duplicate_leads": {"name": nam_c,
                                           "address": addr_c,
                                           "website": web_c,
                                           "phone_number": phno_c,
                                           "total_changes": tot_changes}}
    
    await run_in_threadpool(db.commit)

    return {"success": True, "result": status}

@lead_router.patch("/leads/reinstate/{lead_id}")
def reinstate(lead_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    if current_user.role != Role.BOSS:
        raise HTTPException(status_code=403, detail="Need to be the manager to reinstate leads for this team")

    query = select(Lead).where(Lead.id == lead_id, Lead.team_id == current_user.team_id)
    lead = db.execute(query).scalar_one_or_none()

    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    if lead.completed is False:
        raise HTTPException(status_code=400, detail="Lead not completed")

    lead.flag = lead.completed = False
    lead.assigned_to = lead.claimed_at = None
    
    db.commit()

    return {"success": True}

@lead_router.patch("/leads/{lead_id}/claim")
def claim_lead(lead_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Lead).where(Lead.id == lead_id, Lead.team_id == current_user.team_id)
    lead = db.execute(query).scalar_one_or_none()

    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    if lead.completed:
        raise HTTPException(status_code=409, detail="Lead already completed")

    if lead.assigned_to is not None:
        raise HTTPException(status_code=409, detail="Lead already claimed")

    query = select(LeadBatch).where(LeadBatch.id == lead.batch_id)
    batch = db.execute(query).scalar_one_or_none()

    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")

    if not batch.published:
        raise HTTPException(status_code=403, detail="Batch not yet published by manager")

    lead.assigned_to = current_user.id
    lead.claimed_at = datetime.now(timezone.utc)

    db.commit()

    return {"success": True}

@lead_router.post("/leads/{lead_id}/log")
def log_lead(lead_id: int, payload: LeadLog, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Lead).where(Lead.id == lead_id, Lead.team_id == current_user.team_id)
    lead = db.execute(query).scalar_one_or_none()

    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    if lead.completed:
        raise HTTPException(status_code=409, detail="Lead already completed")

    if lead.assigned_to is None:
        raise HTTPException(status_code=409, detail="Lead not claimed yet")

    if lead.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail="Lead claimed by another user")

    new_record = CallRecord(lead_id = lead_id,
                            user_id = current_user.id,
                            log = payload.log)

    db.add(new_record)
    db.commit()

    return {"success": True}

@lead_router.patch("/leads/{lead_id}/complete")
def complete_lead(lead_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Lead).where(Lead.id == lead_id, Lead.team_id == current_user.team_id)
    lead = db.execute(query).scalar_one_or_none()

    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    if lead.completed:
        raise HTTPException(status_code=409, detail="Lead already completed")

    if lead.assigned_to is None:
        raise HTTPException(status_code=409, detail="Lead not claimed yet")

    if lead.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail="Lead claimed by another user")

    has_calls = db.execute(select(exists().where(CallRecord.lead_id == lead_id))).scalar()

    if not has_calls:
        raise HTTPException(status_code=409, detail="no call record found, Log call outcome first")

    lead.completed = True

    db.commit()

    return {"success": True}

@lead_router.post("/leads/{lead_id}/return")
def return_lead(lead_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Lead).where(Lead.id == lead_id, Lead.team_id == current_user.team_id)
    lead = db.execute(query).scalar_one_or_none()

    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    if lead.completed:
        raise HTTPException(status_code=409, detail="Cannot return a completed Lead")

    if lead.assigned_to is None:
        raise HTTPException(status_code=409, detail="Cannot return unclaimed lead")

    if lead.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail="Lead claimed by another user")
    
    lead.assigned_to = None
    lead.claimed_at = None

    db.commit()

    return {"success": True}

@lead_router.post("/leads/{lead_id}/clear-flag")
def clear_flag(lead_id: int, current_user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = select(Lead).where(Lead.id == lead_id, Lead.team_id == current_user.team_id)
    lead = db.execute(query).scalar_one_or_none()

    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    lead.flag = False

    db.commit()

    return {"success": True}
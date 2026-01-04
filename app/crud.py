from sqlalchemy.orm import Session
from . import models, schemas
import uuid
import datetime

def create_request_log(db: Session, request_data: dict, risk: float, cost: float, status: str = "PENDING"):
    db_req = models.RequestLog(
        request_id=str(uuid.uuid4()),
        status=status,
        prompt_preview=request_data.get("messages", [])[-1].get("content", "")[:500],
        risk_score=risk,
        token_cost=cost,
        metadata_json=str(request_data)
    )
    db.add(db_req)
    db.commit()
    db.refresh(db_req)
    return db_req

def get_request_by_id(db: Session, request_id: int):
    return db.query(models.RequestLog).filter(models.RequestLog.id == request_id).first()

def get_request_by_uuid(db: Session, uuid: str):
    return db.query(models.RequestLog).filter(models.RequestLog.request_id == uuid).first()

def get_pending_requests(db: Session):
    return db.query(models.RequestLog).filter(models.RequestLog.status == "PENDING_APPROVAL").all()

def get_all_requests(db: Session, limit: int = 50):
    return db.query(models.RequestLog).order_by(models.RequestLog.timestamp.desc()).limit(limit).all()

def update_request_status(db: Session, request_id: str, new_status: str):
    db_req = get_request_by_uuid(db, request_id)
    if db_req:
        db_req.status = new_status
        db.commit()
        db.refresh(db_req)
    return db_req

import uuid
from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import json
import os

from .database import engine, Base, get_db
from . import models, schemas, logic

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Control Plane Proxy")

# Allow Extension to call us
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, specify extension ID
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalyzeRequest(schemas.BaseModel):
    text: str

@app.post("/v1/analyze")
def analyze_prompt(req: AnalyzeRequest):
    """Fast check for the browser extension."""
    risk_score = logic.calculate_risk([{"content": req.text}])
    return {
        "risk_score": risk_score,
        "is_safe": risk_score <= 0.8
    }

@app.get("/", response_class=HTMLResponse)
def root():
    return """
    <h1>AI Control Plane Proxy</h1>
    <ul>
        <li><a href="/chat">Chat Interface</a> (End User)</li>
        <li><a href="/dashboard">Admin Dashboard</a> (Security Team)</li>
        <li><a href="/docs">API Documentation</a></li>
    </ul>
    """

@app.get("/chat", response_class=HTMLResponse)
def chat_ui():
    with open("app/templates/chat.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/dashboard", response_class=HTMLResponse)
def admin_ui():
    with open("app/templates/admin.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/v1/chat/completions", response_model=schemas.ChatResponse, status_code=status.HTTP_200_OK)
def chat_completions(
    request: schemas.ChatRequest, 
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """
    OpenAI-compatible endpoint. Intercepts, Analyzes, then Forwards.
    """
    # Extract API Key from header if present
    api_key = None
    if authorization and authorization.startswith("Bearer "):
        api_key = authorization.split(" ")[1]

    # 1. Extract content
    messages_dicts = [m.model_dump() for m in request.messages]
    
    # 2. Risk & Cost Analysis
    risk_score = logic.calculate_risk(messages_dicts)
    token_cost = logic.calculate_cost(messages_dicts, request.model)
    
    req_id = str(uuid.uuid4())
    
    # 3. Decision Logic
    if risk_score > 0.8:
        # High Risk -> Queue
        db_log = models.RequestLog(
            request_id=req_id,
            prompt_preview=json.dumps(messages_dicts),
            status="PENDING",
            risk_score=risk_score,
            token_cost=token_cost,
            metadata_json=json.dumps({
                "model": request.model, 
                "max_tokens": request.max_tokens,
                # In a real app, storing user keys is risky. 
                # For this demo, we might skip storing it and require admin to use a system key,
                # or we could store it encrypted. We'll skip storing for security demo purposes.
                "original_api_key_present": bool(api_key) 
            })
        )
        db.add(db_log)
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_202_ACCEPTED, 
            detail={"message": "Request flagged for manual approval", "request_id": req_id, "risk_score": risk_score}
        )
    
    else:
        # Safe -> Execute
        response_data = logic.execute_llm_request(messages_dicts, request.model, api_key)
        
        # Log completion
        db_log = models.RequestLog(
            request_id=req_id,
            prompt_preview=json.dumps(messages_dicts),
            status="COMPLETED",
            risk_score=risk_score,
            token_cost=token_cost,
            metadata_json=json.dumps({"model": request.model}),
            response_body=json.dumps(response_data)
        )
        db.add(db_log)
        db.commit()
        
        return response_data

@app.get("/admin/requests", response_model=List[schemas.RequestLogRead])
def list_requests(status: str = None, db: Session = Depends(get_db)):
    """List requests."""
    query = db.query(models.RequestLog)
    if status:
        query = query.filter(models.RequestLog.status == status.upper())
    return query.all()

@app.post("/admin/approve/{request_id}")
def approve_request(
    request_id: str, 
    db: Session = Depends(get_db),
    # Admin can provide a key to execute the pending request
    authorization: Optional[str] = Header(None) 
):
    """Approve a pending request and execute it."""
    db_req = db.query(models.RequestLog).filter(models.RequestLog.request_id == request_id).first()
    if not db_req:
        raise HTTPException(status_code=404, detail="Request not found")
        
    if db_req.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Request is {db_req.status}, cannot approve")

    # Extract API Key
    api_key = None
    if authorization and authorization.startswith("Bearer "):
        api_key = authorization.split(" ")[1]

    # Reconstitute request
    try:
        messages = json.loads(db_req.prompt_preview)
        meta = json.loads(db_req.metadata_json)
        model = meta.get("model", "gpt-3.5-turbo")
    except:
        messages = [{"role": "user", "content": "Error recovering prompt"}]
        model = "gpt-3.5-turbo"

    # Execute
    response_data = logic.execute_llm_request(messages, model, api_key)
    
    # Update DB
    db_req.status = "APPROVED"
    db_req.response_body = json.dumps(response_data)
    db.commit()
    
    return response_data

@app.post("/admin/reject/{request_id}")
def reject_request(request_id: str, db: Session = Depends(get_db)):
    """Reject a pending request."""
    db_req = db.query(models.RequestLog).filter(models.RequestLog.request_id == request_id).first()
    if not db_req:
        raise HTTPException(status_code=404, detail="Request not found")
        
    db_req.status = "REJECTED"
    db.commit()
    return {"message": "Request rejected"}

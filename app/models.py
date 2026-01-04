from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from sqlalchemy.sql import func
from .database import Base

class RequestLog(Base):
    __tablename__ = "request_logs"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(String, unique=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    prompt_preview = Column(Text)  # Store truncated prompt or full
    status = Column(String)  # PENDING, APPROVED, REJECTED, COMPLETED
    risk_score = Column(Float)
    token_cost = Column(Float)
    metadata_json = Column(Text, default="{}") # Store extra headers or model info
    response_body = Column(Text, nullable=True) # For audit

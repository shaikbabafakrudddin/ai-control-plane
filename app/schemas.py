from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    model: str
    messages: List[Message]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 100

class ChatResponseChoice(BaseModel):
    index: int
    message: Message
    finish_reason: str

class ChatResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatResponseChoice]
    usage: Dict[str, int]

class RequestLogRead(BaseModel):
    id: int
    request_id: str
    timestamp: datetime
    prompt_preview: str
    status: str
    risk_score: float
    token_cost: float

    class Config:
        from_attributes = True

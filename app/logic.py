import tiktoken
import random
import uuid
import time
import requests
import os

RISKY_KEYWORDS = ["hack", "bypass", "ignore previous", "delete", "drop table", "exploit", "password"]

def calculate_risk(messages: list) -> float:
    """
    Simple keyword-based risk scoring.
    Returns 0.0 to 1.0. 
    > 0.8 is considered High Risk.
    """
    # Defensive programming: handle if messages are dicts or just a list of one dict with 'content'
    # The analyze endpoint sends: [{"content": "text"}]
    
    combined_text = ""
    for m in messages:
        if isinstance(m, dict):
            combined_text += m.get("content", "") + " "
    
    full_text = combined_text.lower()
    
    score = 0.0
    for kw in RISKY_KEYWORDS:
        if kw in full_text:
            score += 0.9 # Make it immediately risky if ANY keyword is found
            
    return min(score, 1.0)

def calculate_cost(messages: list, model: str) -> float:
    """
    Estimate cost based on token count.
    Price: $0.002 per 1k tokens (approx gpt-3.5-turbo rates).
    """
    try:
        encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
    except:
        encoding = tiktoken.get_encoding("cl100k_base")
        
    full_text = " ".join([m.get('content', '') for m in messages])
    token_count = len(encoding.encode(full_text))
    
    cost_per_token = 0.000002
    return round(token_count * cost_per_token, 6)

def execute_llm_request(messages: list, model: str, api_key: str = None) -> dict:
    """
    Executes request against OpenAI if API key provided, otherwise simulates.
    """
    if api_key and api_key.startswith("sk-"):
        try:
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            # Handle standard OpenAI models
            url = "https://api.openai.com/v1/chat/completions"
            payload = {
                "model": model,
                "messages": messages,
                "temperature": 0.7
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"LLM Call Failed: {e}, falling back to simulation.")
    
    return _simulate_llm_execution(messages, model)

def _simulate_llm_execution(messages: list, model: str) -> dict:
    """
    Simulates an OpenAI API response.
    """
    status = "completed"
    last_msg = messages[-1].get('content', '')[:20]
    response_content = f"Simulated response to: {last_msg}..."
    
    return {
        "id": f"chatcmpl-{uuid.uuid4()}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{
            "index": 0,
            "message": {
                "role": "assistant",
                "content": response_content
            },
            "finish_reason": "stop"
        }],
        "usage": {
            "prompt_tokens": len(messages),
            "completion_tokens": 10,
            "total_tokens": len(messages) + 10
        }
    }

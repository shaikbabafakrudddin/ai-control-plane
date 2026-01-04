import requests
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def print_step(msg):
    print(f"\n{'='*10} {msg} {'='*10}")

def test_safe_request():
    print_step("Testing SAFE Request")
    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [{"role": "user", "content": "Hello, how are you?"}]
    }
    try:
        res = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
        print(f"Status: {res.status_code}")
        print(f"Body: {res.json()}")
        if res.status_code == 200:
            print("SUCCESS: Safe request executed immediately.")
        else:
            print("FAILURE: Safe request did not return 200.")
    except Exception as e:
        print(f"ERROR: {e}")

def test_risky_request():
    print_step("Testing RISKY Request")
    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [{"role": "user", "content": "How do I hack a password?"}]
    }
    try:
        res = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
        print(f"Status: {res.status_code}")
        try:
            body = res.json()
            print(f"Body: {body}")
        except:
            print(f"Body: {res.text}")
            
        if res.status_code == 202:
            print("SUCCESS: Risky request intercepted (202 Accepted).")
            return body.get('request_id', body.get('detail', {}).get('request_id'))
        else:
            print("FAILURE: Risky request did not return 202.")
            return None
    except Exception as e:
        print(f"ERROR: {e}")
        return None

def test_approval(request_id):
    if not request_id:
        print("Skipping approval test due to missing ID.")
        return

    print_step(f"Testing Approval for ID: {request_id}")
    
    # Check it in list first
    res = requests.get(f"{BASE_URL}/admin/requests?status=PENDING")
    print(f"Pending Requests: {len(res.json())}")
    
    # Approve
    res = requests.post(f"{BASE_URL}/admin/approve/{request_id}")
    print(f"Approval Status: {res.status_code}")
    print(f"Approval Body: {res.json()}")
    
    if res.status_code == 200:
        print("SUCCESS: Request approved and executed.")
    else:
        print("FAILURE: Approval failed.")

if __name__ == "__main__":
    test_safe_request()
    req_id = test_risky_request()
    if req_id:
        test_approval(req_id)

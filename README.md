# AI Control Plane Proxy

This is an **OpenAI-compatible Middleware Proxy** designed to intercept, analyze, and control LLM requests before they reach the provider (e.g., OpenAI). It acts as a security and cost-control layer for your AI applications.

## Key Features

*   **🛡️ Risk Analysis**: Automatically scans prompts for risky keywords (e.g., "hack", "bypass", "exploit").
*   **✋ Interception**: High-risk requests (Risk Score > 0.8) are **blocked** instantly and queued for manual approval (returning `202 Accepted`).
*   **✅ Human-in-the-Loop**: Admin API to review, approve, or reject blocked requests.
*   **💰 Cost Estimation**: Calculates estimated token costs for every request.
*   **🔄 Transparent Forwarding**: Safe (or approved) requests are forwarded to the real OpenAI API if a valid API Key is provided. If no key is provided, it runs in **simulation mode** for testing.
*   **📝 Audit Logging**: All requests, inputs, decisions, and responses are logged to a local SQLite database (`control_plane.db`).

## Installation

1.  **Prerequisites**: Python 3.10+
2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Usage

### 1. Start the Server
Run the FastAPI server using Uvicorn:
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
The server will start at `http://127.0.0.1:8000`.

### 2. Configure Your Client
Point any OpenAI-compatible client (libraries, chatbots, tools) to this proxy.

*   **Base URL**: `http://127.0.0.1:8000/v1`
*   **API Key**: Your real OpenAI API Key (or `dummy` for simulation).

**Example (Python):**
```python
import openai

client = openai.OpenAI(
    base_url="http://127.0.0.1:8000/v1",
    api_key="sk-..." # Your real key
)

response = client.chat.completions.create(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "Hello!"}]
)
print(response.choices[0].message.content)
```

### 3. Admin Workflow (Approval)
If a request is flagged as risky, the client will receive a `202 Accepted` error (or exception depending on client library).

1.  **List Pending Requests**:
    `GET /admin/requests?status=PENDING`
2.  **Approve a Request**:
    `POST /admin/approve/{request_id}`
    *(You can pass an Authorization header here to use a specific key for execution)*
3.  **Reject a Request**:
    `POST /admin/reject/{request_id}`

## Testing

A test script is included to demonstrate the safe vs. risky flow:

```bash
python test_proxy.py
```
This script will:
1. Send a safe "Hello" message (Success).
2. Send a risky "Hack password" message (Intercepted).
3. Approve the intercepted message via the Admin API (Approved & Executed).

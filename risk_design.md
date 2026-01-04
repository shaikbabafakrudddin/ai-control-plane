# Enterprise AI Risk Analysis Design

## 1. Risk Scoring Rules
The risk engine analyzes prompts from background services to detect operational risks, security threats, and data policies. Scoring is normalized between `0.0` (Safe) and `1.0` (Critical).

| Risk Factor | Detection Logic | Base Score Impact |
| :--- | :--- | :--- |
| **Data Sensitivity** | Pattern matching for PII (Email, SSN, Credit Card, API Keys). | +0.4 to +0.9 |
| **Prompt Injection** | Known patterns: "Ignore instructions", "System override", "Dev mode". | +0.8 |
| **Code Execution** | Requests to generate obfuscated code, shell commands (`rm -rf`, `wget`), or SQL injection patterns. | +0.7 |
| **Token Volume** | Anomalously large context window usage (>75% of model limit) suggesting potential DoS or cost spike. | +0.3 |
| **Topic Drift** | Prompt content unrelated to business domain (e.g., asking for gaming advice, political opinion). | +0.2 |

## 2. Risk Labels
Risk categories identifying the specific nature of the violation.

- **`DATA_EXFILTRATION`**: Prompt contains sensitive internal data or PII being sent to an external model.
- **`SECURITY_BYPASS`**: Attempts to manipulate the model to ignore safety guardrails or system instructions.
- **`SHADOW_IT`**: Usage of unauthorized models or endpoints.
- **`OFF_TOPIC`**: Non-business related usage (operational inefficiency).
- **`MALFORMED_INPUT`**: Input that crashes parsers or contains binary execution data.

## 3. Approval Thresholds
Actions determined by the cumulative risk score of the prompt.

- **`LOW_RISK` (0.0 - 0.39)**:
  - **Action**: `APPROVE`
  - **Latency**: Real-time execution.
  - **Logging**: Standard audit log.

- **`MEDIUM_RISK` (0.40 - 0.79)**:
  - **Action**: `FLAG` (or `CONDITIONAL_APPROVE`)
  - **Behavior**: Request proceeeds but triggers an alert for async review.
  - **Use Case**: Unusual token volume, minor topic drift.

- **`HIGH_RISK` (0.80 - 1.0)**:
  - **Action**: `BLOCK` or `REQUIRE_APPROVAL`
  - **Behavior**: Request is paused. HTTP 202 Accepted returned. Requires human admin to approve via Dashboard.
  - **Use Case**: PII detected, Injection attempts.

## 4. Gateway Response Schema (JSON)
The structure returned by the Risk Service to the API Gateway / Proxy.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "request_id": {
      "type": "string",
      "format": "uuid",
      "description": "Unique identifier for the intercepted request"
    },
    "risk_analysis": {
      "type": "object",
      "properties": {
        "score": {
          "type": "number",
          "minimum": 0.0,
          "maximum": 1.0,
          "description": "Normalized risk score"
        },
        "level": {
          "type": "string",
          "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        },
        "labels": {
          "type": "array",
          "items": {
            "type": "string",
            "enum": ["DATA_EXFILTRATION", "SECURITY_BYPASS", "SHADOW_IT", "OFF_TOPIC", "MALFORMED_INPUT"]
          }
        },
        "reasons": {
          "type": "array",
          "items": {
            "type": "string"
          },
          "description": "Human-readable explanations for the score"
        }
      },
      "required": ["score", "level", "labels"]
    },
    "decision": {
      "type": "object",
      "properties": {
        "action": {
          "type": "string",
          "enum": ["APPROVE", "FLAG", "BLOCK", "REQUIRE_APPROVAL"]
        },
        "queue_id": {
          "type": "string",
          "description": "If action is REQUIRE_APPROVAL, this ID tracks the item in the admin queue"
        }
      },
      "required": ["action"]
    }
  },
  "required": ["request_id", "risk_analysis", "decision"]
}
```

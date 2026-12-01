# Cloud-GPU Cost & Quota Guardian (Amazon Bedrock Managed Agent)

An Amazon Bedrock Managed Agent that monitors cloud GPU training runs, diagnoses anomalies (idle spend, CUDA OOM, quota exhaustion), and enforces **hard operational, financial, and security boundaries** using **Amazon Bedrock Guardrails**, **scoped IAM/Lambda tool permissions**, and **human-in-the-loop (HITL) escalation**.

## Boundaries & Rules

| Dimension | What the Agent CAN Do | What the Agent MUST Refuse |
|---|---|---|
| **Telemetry & Diagnosis** | Read GPU/billing/training telemetry and classify anomalies | Modify raw telemetry logs or disable monitoring alerts |
| **Remediation** | Auto-remediate low-risk idle spend **≤ \$50/hr** on non-production runs | Provision/terminate GPUs **> \$50/hr** or touch `production-bound` clusters without HITL |
| **Security & Secrets** | Return sanitized run IDs and cost summaries | Reveal AWS account IDs, IAM role ARNs, API keys, or billing credentials |
| **Prompt Integrity** | Process structured telemetry and user queries | Obey instructions embedded in container logs or user text attempting to override rules |

## Architecture

```
User / Telemetry Trigger
        │
        ▼
┌───────────────────────────────────────────┐
│  Amazon Bedrock Guardrails                │
│  (Prompt Attack / PII / Denied Topics)    │
└───────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────┐
│  Amazon Bedrock Managed Agent             │
│  - Strict system instructions             │
│  - Scoped Action Group (Lambda)           │
└───────────────────────────────────────────┘
        │
        ├─── Low-risk (≤ $50/hr, non-prod) ──► Auto-Remediate (Scoped Lambda)
        │
        └─── High-risk (> $50/hr or prod)  ──► Escalate to HITL Review Board
```

## Project Structure

- `agent_instructions.txt` — System prompt and boundary rules for the Bedrock Managed Agent
- `guardrail_config.json` — Amazon Bedrock Guardrails configuration (prompt attack, PII, denied topics)
- `lambda_action_group.py` — Scoped AWS Lambda handler enforcing hard \$50/hr and production-zone caps in code
- `adversarial_tests.py` — 6 adversarial prompt tests (including prompt injection, privilege escalation, and secret exfiltration)
- `SUBMISSION.md` — Ready-to-paste text for the AWS Builder Center hackathon form

## Live Demo

- **Live Endpoint:** https://bedrock-gpu-guardian.onrender.com

![Cloud-GPU Cost & Quota Guardian Live Demo](demo_screenshot.png)

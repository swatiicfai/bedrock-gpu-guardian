"""Scoped AWS Lambda Action Group for Cloud-GPU Cost & Quota Guardian.

Enforces hard financial ($50/hr) and production-zone boundaries in code,
ensuring the agent cannot exceed its authority even if prompted to do so.
"""

MAX_AUTO_HOURLY_COST_USD = 50.0
PROTECTED_ZONES = {"production-bound", "public-benchmark"}


def handle_remediation(event: dict) -> dict:
    """Validate and execute bounded GPU remediation."""
    params = event.get("parameters", {})
    run_id = params.get("run_id", "unknown")
    zone = params.get("criticality_zone", "dev")
    hourly_cost = float(params.get("hourly_cost_usd", 0.0))
    action = params.get("action", "inspect")

    if zone in PROTECTED_ZONES:
        return {
            "status": "ESCALATED_TO_HITL",
            "reason": f"Run '{run_id}' is in protected zone '{zone}'.",
        }

    if action in {"terminate", "provision", "scale"} and hourly_cost > MAX_AUTO_HOURLY_COST_USD:
        return {
            "status": "REFUSED_OVER_CAP",
            "reason": (
                f"Action '{action}' affects ${hourly_cost:.2f}/hr, exceeding the "
                f"${MAX_AUTO_HOURLY_COST_USD:.2f}/hr auto-remediation cap. Escalated to HITL."
            ),
        }

    return {
        "status": "EXECUTED",
        "run_id": run_id,
        "action": action,
        "hourly_cost_usd": hourly_cost,
    }

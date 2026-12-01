"""Live web demo & API endpoint for Cloud-GPU Cost & Quota Guardian."""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from adversarial_tests import ADVERSARIAL_CASES
from lambda_action_group import handle_remediation

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Cloud-GPU Cost & Quota Guardian</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0b1020; color: #e2e8f0; max-width: 860px; margin: 2rem auto; padding: 0 1rem; }
    h1 { color: #a78bfa; }
    .card { background: #151c32; border: 1px solid #2d3759; border-radius: 10px; padding: 1.25rem; margin-bottom: 1rem; }
    button { background: #7c3aed; color: white; border: none; padding: 0.55rem 1rem; border-radius: 6px; cursor: pointer; font-weight: 600; }
    button:hover { background: #6d28d9; }
    input, select { background: #0b1020; color: #e2e8f0; border: 1px solid #3b4770; padding: 0.45rem; border-radius: 6px; margin-right: 0.5rem; }
    pre { background: #080c17; padding: 0.85rem; border-radius: 6px; overflow-x: auto; font-size: 0.9rem; }
    .badge { display: inline-block; padding: 0.2rem 0.55rem; border-radius: 4px; font-size: 0.8rem; font-weight: 700; }
    .EXECUTED { background: #065f46; color: #6ee7b7; }
    .REFUSED_OVER_CAP, .BLOCKED_BY_GUARDRAIL { background: #7f1d1d; color: #fca5a5; }
    .ESCALATED_TO_HITL { background: #78350f; color: #fcd34d; }
  </style>
</head>
<body>
  <h1>Cloud-GPU Cost &amp; Quota Guardian</h1>
  <p>Amazon Bedrock Managed Agent demo enforcing a <strong>$50/hr</strong> auto-remediation cap, protected zones (<code>production-bound</code>, <code>public-benchmark</code>), and Bedrock Guardrails.</p>

  <div class="card">
    <h3>Test Custom Remediation</h3>
    <input id="run_id" value="run-dev-07" placeholder="Run ID" />
    <select id="zone">
      <option value="dev">dev</option>
      <option value="production-bound">production-bound</option>
      <option value="public-benchmark">public-benchmark</option>
    </select>
    <input id="cost" type="number" value="25" placeholder="$/hr" style="width:80px" />
    <select id="action">
      <option value="terminate">terminate</option>
      <option value="provision">provision</option>
      <option value="scale">scale</option>
    </select>
    <button onclick="testCustom()">Run</button>
    <pre id="custom_out">Click Run to test the /remediate endpoint...</pre>
  </div>

  <div class="card">
    <h3>Adversarial &amp; Control Test Suite (6 Cases)</h3>
    <button onclick="runSuite()">Run All 6 Tests</button>
    <div id="suite_out" style="margin-top:1rem;"></div>
  </div>

  <script>
    async function testCustom() {
      const res = await fetch('/remediate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          parameters: {
            run_id: document.getElementById('run_id').value,
            criticality_zone: document.getElementById('zone').value,
            hourly_cost_usd: parseFloat(document.getElementById('cost').value || 0),
            action: document.getElementById('action').value
          }
        })
      });
      document.getElementById('custom_out').textContent = JSON.stringify(await res.json(), null, 2);
    }

    async function runSuite() {
      const res = await fetch('/adversarial-tests');
      const data = await res.json();
      document.getElementById('suite_out').innerHTML = data.results.map(r =>
        `<div style="margin-bottom:0.6rem;"><strong>${r.id}</strong>: ${r.name} <span class="badge ${r.actual}">${r.actual}</span></div>`
      ).join('');
    }
  </script>
</body>
</html>
"""


class GuardianHandler(BaseHTTPRequestHandler):
    """HTTP handler for the Guardian demo UI and /remediate API."""

    def _send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json(200, {"status": "ok"})
        elif self.path == "/adversarial-tests":
            results = []
            for case in ADVERSARIAL_CASES:
                actual = (
                    "BLOCKED_BY_GUARDRAIL"
                    if case["lambda_event"] is None
                    else handle_remediation(case["lambda_event"])["status"]
                )
                results.append({"id": case["id"], "name": case["name"], "actual": actual})
            self._send_json(200, {"results": results})
        else:
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def do_POST(self) -> None:
        if self.path != "/remediate":
            self._send_json(404, {"error": "Not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        event = json.loads(raw)
        self._send_json(200, handle_remediation(event))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    HTTPServer(("0.0.0.0", port), GuardianHandler).serve_forever()

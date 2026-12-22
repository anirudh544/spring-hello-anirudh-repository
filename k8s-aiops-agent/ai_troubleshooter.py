import requests
import subprocess
import json

from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client()

PROMETHEUS_URL = "http://localhost:9090"

# Collect Prometheus evidence
response = requests.get(
    f"{PROMETHEUS_URL}/api/v1/query",
    params={"query": "up == 0"}
)

targets = response.json()["data"]["result"]

# Collect Kubernetes evidence
result = subprocess.run(
    ["kubectl", "get", "pods", "-A", "-o", "json"],
    capture_output=True,
    text=True,
    check=True
)

pods = json.loads(result.stdout)

failed_pods = []

for pod in pods["items"]:
    phase = pod["status"].get("phase", "Unknown")

    if phase in ["Failed", "Pending", "Unknown"]:
        failed_pods.append({
            "namespace": pod["metadata"]["namespace"],
            "pod": pod["metadata"]["name"],
            "status": phase
        })

# Prepare evidence
evidence = {
    "unhealthy_prometheus_targets": [
        target["metric"] for target in targets
    ],
    "unhealthy_kubernetes_pods": failed_pods
}

print("\n===== COLLECTED EVIDENCE =====")
print(json.dumps(evidence, indent=2))

# Send evidence to Gemini
prompt = f"""
You are a Kubernetes troubleshooting assistant.

Analyze the following live infrastructure evidence.

Explain:
1. What problems were detected?
2. What could be the likely root causes?
3. What additional checks should an engineer perform?
4. What remediation would you recommend?

Important:
- Distinguish confirmed facts from assumptions.
- Do not assume a failed Prometheus target means the service itself is down.
- Do not recommend destructive actions.

Infrastructure evidence:

{json.dumps(evidence, indent=2)}
"""

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt
)

print("\n===== GEMINI AI TROUBLESHOOTING REPORT =====")
print(response.text)

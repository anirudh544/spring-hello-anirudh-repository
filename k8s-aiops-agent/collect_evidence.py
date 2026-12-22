import requests
import subprocess
import json

PROMETHEUS_URL = "http://localhost:9090"

# 1. Get unhealthy Prometheus targets
response = requests.get(
    f"{PROMETHEUS_URL}/api/v1/query",
    params={"query": "up == 0"}
)

targets = response.json()["data"]["result"]

print("\n===== PROMETHEUS EVIDENCE =====")

for target in targets:
    metric = target["metric"]
    print(
        f"Job: {metric.get('job')} | "
        f"Instance: {metric.get('instance')}"
    )

# 2. Get Kubernetes pod information
result = subprocess.run(
    ["kubectl", "get", "pods", "-A", "-o", "json"],
    capture_output=True,
    text=True,
    check=True
)

pods = json.loads(result.stdout)

print("\n===== KUBERNETES EVIDENCE =====")

for pod in pods["items"]:
    namespace = pod["metadata"]["namespace"]
    name = pod["metadata"]["name"]
    phase = pod["status"].get("phase", "Unknown")

    if phase in ["Failed", "Pending", "Unknown"]:
        print(
            f"Namespace: {namespace} | "
            f"Pod: {name} | Status: {phase}"
        )

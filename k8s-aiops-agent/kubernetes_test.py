import subprocess
import json

result = subprocess.run(
    ["kubectl", "get", "pods", "-A", "-o", "json"],
    capture_output=True,
    text=True,
    check=True
)

pods = json.loads(result.stdout)

print("\nKubernetes Pod Health:\n")

for pod in pods["items"]:
    namespace = pod["metadata"]["namespace"]
    name = pod["metadata"]["name"]
    phase = pod["status"].get("phase", "Unknown")

    print(f"Namespace: {namespace} | Pod: {name} | Status: {phase}")

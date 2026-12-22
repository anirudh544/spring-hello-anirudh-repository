import requests
import subprocess
import json

from dotenv import load_dotenv
from google import genai
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

load_dotenv()

client = genai.Client()

app = FastAPI(
    title="Kubernetes AI Troubleshooting Agent",
    version="1.0"
)

PROMETHEUS_URL = "http://172.26.105.182:9090"


class TroubleshootRequest(BaseModel):
    question: str
def collect_evidence():

    # 1. Get unhealthy Prometheus targets
    response = requests.get(
        f"{PROMETHEUS_URL}/api/v1/query",
        params={"query": "up == 0"},
        timeout=10
    )
    response.raise_for_status()

    targets = response.json()["data"]["result"]

    # 2. Get detailed Prometheus target information
    target_response = requests.get(
        f"{PROMETHEUS_URL}/api/v1/targets",
        timeout=10
    )
    target_response.raise_for_status()

    active_targets = target_response.json()["data"]["activeTargets"]

    # Create a lookup using job and instance
    target_details = {}

    for target in active_targets:
        labels = target.get("labels", {})

        key = (
            labels.get("job"),
            labels.get("instance")
        )

        target_details[key] = {
            "health": target.get("health"),
            "lastError": target.get("lastError"),
            "lastScrape": target.get("lastScrape")
        }

    # Combine unhealthy metrics with detailed errors
    unhealthy_targets = []

    for target in targets:
        metric = target["metric"]

        key = (
            metric.get("job"),
            metric.get("instance")
        )

        unhealthy_targets.append({
            **metric,
            **target_details.get(key, {})
        })

    # 3. Get Kubernetes pod information
    result = subprocess.run(
        ["kubectl", "get", "pods", "-A", "-o", "json"],
        capture_output=True,
        text=True,
        check=True,
        timeout=20
    )

    pods = json.loads(result.stdout)

    failed_pods = []

    for pod in pods["items"]:
        phase = pod["status"].get("phase", "Unknown")

        container_details = []

        for container in pod["status"].get("containerStatuses", []):
            state = container.get("state", {})

            details = {
                "container": container.get("name"),
                "restart_count": container.get("restartCount", 0),
                "ready": container.get("ready")
            }

            if "waiting" in state:
                details["state"] = "Waiting"
                details["reason"] = state["waiting"].get("reason")
                details["message"] = state["waiting"].get("message")

            elif "terminated" in state:
                details["state"] = "Terminated"
                details["reason"] = state["terminated"].get("reason")
                details["exit_code"] = state["terminated"].get("exitCode")
                details["message"] = state["terminated"].get("message")

            container_details.append(details)

        if phase in ["Failed", "Pending", "Unknown"]:
            failed_pods.append({
                "namespace": pod["metadata"]["namespace"],
                "pod": pod["metadata"]["name"],
                "status": phase,
                "containers": container_details
            })

    return {
        "unhealthy_prometheus_targets": unhealthy_targets,
        "unhealthy_kubernetes_pods": failed_pods
    }

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/troubleshoot")
def troubleshoot(request: TroubleshootRequest):

    evidence = collect_evidence()

    prompt = f"""
    You are a Kubernetes troubleshooting assistant.

    User question: {request.question}

    Analyze this live infrastructure evidence:
    {json.dumps(evidence, indent=2)}

    Explain:
    1. Detected problems
    2. Likely root causes
    3. Additional checks
    4. Recommended remediation

    Distinguish confirmed facts from assumptions.
    Never recommend destructive actions without verification.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return {
        "question": request.question,
        "evidence": evidence,
        "ai_analysis": response.text
    }

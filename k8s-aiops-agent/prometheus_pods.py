import requests

PROMETHEUS_URL = "http://localhost:9090"

query = 'kube_pod_status_ready{condition="true"} == 0'

response = requests.get(
    f"{PROMETHEUS_URL}/api/v1/query",
    params={"query": query}
)

data = response.json()

print("\nUnhealthy Pods:")

for result in data["data"]["result"]:
    namespace = result["metric"].get("namespace")
    pod = result["metric"].get("pod")

    print(f"Namespace: {namespace} | Pod: {pod}")

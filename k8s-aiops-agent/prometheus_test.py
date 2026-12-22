import requests

PROMETHEUS_URL = "http://localhost:9090"

response = requests.get(
    f"{PROMETHEUS_URL}/api/v1/query",
    params={"query": "up"}
)

data = response.json()

for result in data["data"]["result"]:
    print(
        "Target:", result["metric"].get("job"),
        "| Instance:", result["metric"].get("instance"),
        "| Status:", result["value"][1]
    )

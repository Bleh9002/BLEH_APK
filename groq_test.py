import json
import urllib.request
import urllib.error

key = ""

try:
    with open("/data/data/com.termux/files/home/.config/bleh/groq.env") as f:
        for line in f:
            if line.startswith("GROQ_API_KEY="):
                key = line.strip().split("=", 1)[1]

    if not key:
        print("BLEH: API key not found.")
        raise SystemExit

    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/models",
        headers={"Authorization": "Bearer " + key, "User-Agent": "BLEH-AI/0.1", "Accept": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode())

    print("BLEH: Connected to Groq successfully!")
    print("\nAvailable models:")
    for model in data.get("data", []):
        if model.get("active"):
            print("-", model["id"])

except urllib.error.HTTPError as e:
    print("Groq API error:", e.code)
    print(e.read().decode()[:500])
except Exception as e:
    print("Connection problem:", str(e))

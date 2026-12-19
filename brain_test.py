import json
import urllib.request
import urllib.error

KEY_FILE = "/data/data/com.termux/files/home/.config/bleh/groq.env"
MODEL = "openai/gpt-oss-20b"

with open(KEY_FILE) as f:
    key = f.read().strip().split("=", 1)[1]

messages = [
    {
        "role": "system",
        "content": (
            "You are BLEH, a friendly personal AI assistant. "
            "Speak naturally, casually and intelligently. "
            "Be helpful, honest and conversational. "
            "Do not pretend to control the phone or perform actions "
            "you have not actually performed."
        )
    },
    {
        "role": "user",
        "content": "Hey BLEH! Introduce yourself."
    }
]

payload = {
    "model": MODEL,
    "messages": messages,
    "temperature": 0.7,
    "max_completion_tokens": 300
}

request = urllib.request.Request(
    "https://api.groq.com/openai/v1/chat/completions",
    data=json.dumps(payload).encode(),
    headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "User-Agent": "BLEH-AI/0.1"
    },
    method="POST"
)

try:
    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.loads(response.read().decode())

    print("\nBLEH:", result["choices"][0]["message"]["content"])
    print("\nBLEH AI BRAIN: ONLINE")

except urllib.error.HTTPError as e:
    print("API error:", e.code)
    print(e.read().decode()[:1000])
except Exception as e:
    print("Connection error:", str(e))

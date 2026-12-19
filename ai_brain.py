import json
import re
import time
import urllib.request
import urllib.error
from pathlib import Path
from assistant_tools import (calculate, convert_units, current_datetime, save_note, list_notes, search_notes, add_task, list_tasks, complete_task)
from phone_tools import (
    battery_status, storage_status, wifi_status, device_status,
    open_app, flashlight, wifi_control, set_volume, set_brightness, jarvis_type_text, jarvis_adb_status,
    shizuku_status, shizuku_device_info, shizuku_installed_apps
)

GROQ_MODEL = "openai/gpt-oss-20b"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_KEY_FILE = Path.home() / ".config/bleh/groq.env"
OPENAI_URL = "https://api.openai.com/v1/responses"
OPENAI_KEY_FILE = Path.home() / ".config/bleh/openai.env"

TOOLS = [
    {"type":"function","function":{"name":"battery_status","description":"Read battery percentage, charging state, temperature and health. Never changes settings.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"storage_status","description":"Check available and total Termux storage. Read only.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"wifi_status","description":"Read current Wi-Fi connection details. Never changes Wi-Fi.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"device_status","description":"Read battery, storage and Wi-Fi information together.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"flashlight","description":"Turn flashlight on or off only when explicitly requested.","parameters":{"type":"object","properties":{"state":{"type":"string","enum":["on","off"]}},"required":["state"]}}},
    {"type":"function","function":{"name":"wifi_control","description":"Turn Wi-Fi on or off only when explicitly requested.","parameters":{"type":"object","properties":{"state":{"type":"string","enum":["on","off"]}},"required":["state"]}}},
    {"type":"function","function":{"name":"set_volume","description":"Set volume from 0 to 100 percent.","parameters":{"type":"object","properties":{"level":{"type":"integer","minimum":0,"maximum":100},"stream":{"type":"string","enum":["music","ring","alarm","notification","system"]}},"required":["level"]}}},
    {"type":"function","function":{"name":"set_brightness","description":"Set screen brightness from 0 to 255.","parameters":{"type":"object","properties":{"level":{"type":"integer","minimum":0,"maximum":255}},"required":["level"]}}},
    {"type":"function","function":{"name":"open_app","description":"Open an approved Android app.","parameters":{"type":"object","properties":{"name":{"type":"string","enum":["whatsapp","camera","settings","bluetooth","messages","phone","dialer","discord","bing","claude","tiktok"]}},"required":["name"]}}},
    {"type":"function","function":{"name":"shizuku_status","description":"Check whether the configured Shizuku Android bridge is working. Read-only.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"shizuku_device_info","description":"Read Android manufacturer, model and version through Shizuku. Read-only.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"shizuku_installed_apps","description":"List installed third-party app package names through Shizuku. Read-only.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"type_text","description":"Type user-approved text into the currently focused Android text field through Shizuku or ADB. Never presses Send or Enter. Only use when the user explicitly asks to type text.","parameters":{"type":"object","properties":{"text":{"type":"string","maxLength":2000}},"required":["text"]}}},
    {"type":"function","function":{"name":"calculate","description":"Safely calculate arithmetic or approved math functions.","parameters":{"type":"object","properties":{"expression":{"type":"string","maxLength":240}},"required":["expression"]}}},
    {"type":"function","function":{"name":"convert_units","description":"Convert between supported length, mass, volume, time and temperature units. Use only when the user asks for a unit conversion.","parameters":{"type":"object","properties":{"value":{"type":"number"},"from_unit":{"type":"string","maxLength":30},"to_unit":{"type":"string","maxLength":30}},"required":["value","from_unit","to_unit"]}}},
    {"type":"function","function":{"name":"current_datetime","description":"Get the current local date, time and time zone from the phone.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"save_note","description":"Save a user-requested note locally. Only save when the user asks to save note content.","parameters":{"type":"object","properties":{"title":{"type":"string","maxLength":100},"content":{"type":"string","maxLength":3000}},"required":["title","content"]}}},
    {"type":"function","function":{"name":"list_notes","description":"List locally saved BLEH notes.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"search_notes","description":"Search saved notes by keyword or phrase.","parameters":{"type":"object","properties":{"query":{"type":"string","maxLength":200}},"required":["query"]}}},
    {"type":"function","function":{"name":"add_task","description":"Add a task to the local task list when explicitly requested.","parameters":{"type":"object","properties":{"title":{"type":"string","maxLength":240}},"required":["title"]}}},
    {"type":"function","function":{"name":"list_tasks","description":"List tasks and completion status.","parameters":{"type":"object","properties":{},"required":[]}}},
    {"type":"function","function":{"name":"complete_task","description":"Mark a task complete only when explicitly requested. Use the task ID returned by list_tasks.","parameters":{"type":"object","properties":{"task_id":{"type":"integer","minimum":1}},"required":["task_id"]}}}
]
# BLEH_SHIZUKU_TOOLS_V1

def _read_key(path, provider):
    if not path.is_file():
        raise RuntimeError(provider + " API key file is missing.")
    for line in path.read_text().splitlines():
        if line.startswith(provider.upper() + "_API_KEY="):
            value = line.split("=", 1)[1].strip().strip('"').strip("'")
            if value:
                return value
    # Support the older single-line Groq key format.
    if provider == "groq":
        value = path.read_text().strip()
        if "=" in value:
            value = value.split("=", 1)[1].strip()
        value = value.strip('"').strip("'")
        if value:
            return value
    raise RuntimeError(provider + " API key is empty.")

def get_key():
    return _read_key(OPENAI_KEY_FILE, "openai")

def execute_tool(name, args):
    if not isinstance(args, dict):
        return "Invalid tool arguments."
    if name == "calculate":
        return calculate(args.get("expression"))
    if name == "convert_units":
        return convert_units(args.get("value"), args.get("from_unit"), args.get("to_unit"))
    if name == "current_datetime":
        return current_datetime()
    if name == "save_note":
        return save_note(args.get("title"), args.get("content"))
    if name == "list_notes":
        return list_notes()
    if name == "search_notes":
        return search_notes(args.get("query"))
    if name == "add_task":
        return add_task(args.get("title"))
    if name == "list_tasks":
        return list_tasks()
    if name == "complete_task":
        return complete_task(args.get("task_id"))
    if name == "type_text":
        text = args.get("text")
        if not isinstance(text, str) or len(text) > 2000:
            return "Invalid text or text exceeds 2,000 characters."
        print("\nBLEH wants to type this into the currently focused field:\n" + text)
        try:
            approval = input("Approve typing? [y/N]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return "Typing cancelled; no text was entered."
        if approval not in ("y", "yes"):
            return "Typing cancelled; no text was entered."
        return jarvis_type_text(text)
    if name == "shizuku_status":
        return shizuku_status()
    if name == "shizuku_device_info":
        return shizuku_device_info()
    if name == "shizuku_installed_apps":
        return shizuku_installed_apps()
    if name == "battery_status":
        return battery_status()
    if name == "storage_status":
        return storage_status()
    if name == "wifi_status":
        return wifi_status()
    if name == "device_status":
        return device_status()
    if name == "flashlight":
        return flashlight(args.get("state"))
    if name == "wifi_control":
        return wifi_control(args.get("state"))
    if name == "set_volume":
        level = args.get("level")
        stream = args.get("stream", "music")
        if type(level) is not int or not 0 <= level <= 100:
            return "Volume must be from 0 to 100 percent."
        if stream not in ("music", "ring", "alarm", "notification", "system"):
            return "Unsupported audio stream."
        return set_volume(round(level * 15 / 100), stream)
    if name == "set_brightness":
        level = args.get("level")
        if type(level) is not int or not 0 <= level <= 255:
            return "Brightness must be from 0 to 255."
        return set_brightness(level)
    if name == "open_app":
        app = args.get("name")
        if app not in ("whatsapp", "camera", "settings", "bluetooth", "messages", "phone", "dialer", "discord", "bing", "claude", "tiktok"):
            return "That app is not approved."
        if app in ("phone", "dialer"):
            app = "dialer"
        return open_app(app)
    return "Unsupported phone action."


def _post_json(url, key, payload, provider):
    last_error = None
    for attempt in range(3):
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "User-Agent": "BLEH-AI/3.0"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:400]
            last_error = RuntimeError(
                provider + " API HTTP " + str(exc.code) + ": " + detail
            )
            if exc.code not in (408, 429, 500, 502, 503, 504):
                raise last_error
            retry = exc.headers.get("Retry-After", "")
            try:
                delay = min(8, max(1, int(retry))) if retry else 2 ** attempt
            except ValueError:
                delay = 2 ** attempt
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            delay = 2 ** attempt
        if attempt < 2:
            time.sleep(delay)
    raise RuntimeError(provider + " connection failed: " + str(last_error))

def _instructions(history):
    rules = """
You are BLEH, a personal Android assistant.
Understand natural language, slang, typos, incomplete sentences and speech transcription mistakes.
Use conversation context. Ask a short clarification only when genuinely necessary.
Be natural, helpful and concise. Do not sound like customer support.
Use device tools when relevant. Never invent device information.
Shizuku tools are read-only except approved text entry. Never expose arbitrary shell execution.
A question asking whether Wi-Fi or the flashlight is on is READ-ONLY. Never change a setting just to answer.
Only change settings or open apps when the user clearly requests that action.
For volume, interpret percentages as 0-100. For brightness, convert percentages to the tool range.
Never claim an action succeeded unless the tool result supports it.
Never claim to send messages, make calls, or change permissions when no tool exists.
Mention low battery at 20 percent or below and low storage below 1 GB.
You can calculate using the safe calculator, convert common units (including temperature), read the phone local date/time, save and search notes, and manage a task list when the user asks. Never invent saved notes or tasks. Mark tasks complete only after an explicit request.
When a note or task is saved, confirm only the tool result; do not imply cloud sync.
Never delete files or change settings without permission.
Do not claim background monitoring. Status warnings happen when a check is performed.
"""
    systems = [
        str(m.get("content", "")) for m in history
        if isinstance(m, dict) and m.get("role") == "system"
    ]
    return "\n".join(systems + [rules])

def _history_input(history):
    result = []
    for m in history:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        if role not in ("user", "assistant"):
            continue
        content = m.get("content", "")
        if isinstance(content, str) and content:
            result.append({"role": role, "content": content})
    return result

def _openai_tools():
    result = []
    for item in TOOLS:
        fn = item.get("function", {})
        result.append({
            "type": "function",
            "name": fn["name"],
            "description": fn.get("description", ""),
            "parameters": fn.get("parameters", {
                "type": "object", "properties": {}, "required": []
            }),
            "strict": False
        })
    return result

def _openai_online(history):
    key = get_key()
    model = "gpt-6.2-sol"
    for line in OPENAI_KEY_FILE.read_text().splitlines():
        if line.startswith("OPENAI_MODEL="):
            model = line.split("=", 1)[1].strip() or model

    instructions = _instructions(history)
    inputs = _history_input(history)
    if not inputs:
        raise RuntimeError("No user message was supplied.")

    for round_number in range(5):
        payload = {
            "model": model,
            "instructions": instructions,
            "input": inputs,
            "tools": _openai_tools(),
            "tool_choice": "auto",
            "parallel_tool_calls": False,
            "max_output_tokens": 900
        }
        data = _post_json(OPENAI_URL, key, payload, "OpenAI")
        if data.get("error"):
            raise RuntimeError("OpenAI response error: " + str(data["error"])[:400])

        output = data.get("output") or []
        calls = [x for x in output if x.get("type") == "function_call"]

        if not calls:
            texts = []
            for item in output:
                if item.get("type") == "message":
                    for part in item.get("content", []):
                        if part.get("type") == "output_text":
                            texts.append(part.get("text", ""))
                        elif part.get("type") == "refusal":
                            texts.append(part.get("refusal", ""))
            answer = "\n".join(x for x in texts if x).strip()
            if answer:
                return answer
            raise RuntimeError("OpenAI returned no usable text.")

        if data.get("status") not in (None, "completed"):
            raise RuntimeError("OpenAI response was not completed.")

        # Return the model's complete output items before tool results.
        inputs.extend(output)
        if len(calls) > 8:
            raise RuntimeError("Tool-call limit reached.")

        for call in calls:
            name = call.get("name", "")
            call_id = call.get("call_id", "")
            if not call_id:
                raise RuntimeError("OpenAI returned a tool call without an ID.")
            try:
                args = json.loads(call.get("arguments") or "{}")
                result = execute_tool(name, args)
            except Exception as exc:
                result = "Action failed: " + str(exc)
            inputs.append({
                "type": "function_call_output",
                "call_id": call_id,
                "output": str(result)
            })

    return "I reached the phone-action limit for this request. Tell me what you'd like me to do next."

def _groq_online(history):
    key = _read_key(GROQ_KEY_FILE, "groq")
    messages = [
        dict(m) for m in history
        if isinstance(m, dict) and m.get("role") in
        ("system", "user", "assistant")
    ]
    rules = _instructions(history)
    if messages and messages[0].get("role") == "system":
        messages[0]["content"] = str(messages[0].get("content", "")) + "\n" + rules
    else:
        messages.insert(0, {"role": "system", "content": rules})

    for _ in range(5):
        payload = {
            "model": GROQ_MODEL,
            "messages": messages,
            "tools": TOOLS,
            "tool_choice": "auto",
            "max_completion_tokens": 900
        }
        data = _post_json(GROQ_URL, key, payload, "Groq")
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Groq returned an empty response.")
        message = choices[0].get("message") or {}
        calls = message.get("tool_calls") or []
        if not calls:
            return (message.get("content") or "I couldn't form a reply.").strip()
        messages.append(message)
        for call in calls:
            fn = call.get("function") or {}
            try:
                args = json.loads(fn.get("arguments") or "{}")
                result = execute_tool(fn.get("name"), args)
            except Exception as exc:
                result = "Action failed: " + str(exc)
            messages.append({
                "role": "tool",
                "tool_call_id": call.get("id", ""),
                "content": str(result)
            })
    return "I reached the phone-action limit for this request."

def offline_brain(history):
    user_text = next((str(m.get("content","")) for m in reversed(history) if m.get("role") == "user"), "")
    words = re.sub(r"[^a-z0-9% ]", " ", user_text.lower())
    words = " ".join(words.split())

    if any(x in words for x in ("what time", "current time", "what date", "today's date", "current date")):
        return current_datetime()
    if words.startswith(("calculate ", "what is ", "what's ")):
        expression = re.sub(r"^(calculate|what is|what's)\s+", "", user_text.strip(), flags=re.I)
        if re.search(r"[0-9][0-9 .+*/()%^-]*", expression):
            return calculate(expression)
    if any(x in words for x in ("my notes", "list notes", "show notes")):
        return list_notes()
    if any(x in words for x in ("my tasks", "list tasks", "show tasks", "to do list")):
        return list_tasks()
    if any(x in words for x in ("battery", "charging", "charge level")):
        return battery_status()
    if any(x in words for x in ("storage", "space left", "free space", "memory left")):
        return storage_status()
    if any(x in words for x in ("wifi status", "wi fi status", "wifi connection", "connected to wifi", "is my wifi", "is wi fi")):
        return wifi_status()
    if any(x in words for x in ("device status", "phone status", "how is my phone")):
        return device_status()
    if any(x in words for x in ("shizuku status", "is shizuku working", "check shizuku")):
        return shizuku_status()
    if any(x in words for x in ("what phone is this", "phone model", "device model", "android version")):
        return shizuku_device_info()
    if any(x in words for x in ("installed apps", "apps installed", "list my apps", "what apps do i have")):
        return shizuku_installed_apps()
    if any(x in words for x in ("hello", "hey bleh", "hi bleh")):
        return "Hey! I'm here. My online AI is unavailable, but my phone controls and Shizuku tools still work where Android permits."

    if any(x in words for x in ("turn off", "switch off", "disable")):
        state = "off"
    elif any(x in words for x in ("turn on", "switch on", "enable")):
        state = "on"
    else:
        state = None

    if "flashlight" in words or "torch" in words:
        if state:
            return flashlight(state)
        return "I can turn the flashlight on or off. Which do you want?"
    if "wifi" in words or "wi fi" in words:
        if state:
            return wifi_control(state)
        return wifi_status()

    if "volume" in words or "sound" in words or "mute" in words:
        if "mute" in words:
            return set_volume(0)
        match = re.search(r"\b(\d{1,3})\s*(?:percent|%)?", words)
        if match and any(x in words for x in ("set", "volume", "sound")):
            value = int(match.group(1))
            if 0 <= value <= 100:
                return set_volume(round(value * 15 / 100))
        if "increase" in words or "louder" in words:
            return set_volume(10)
        if "decrease" in words or "quieter" in words:
            return set_volume(3)
        return "Tell me the volume percentage you want."

    if "brightness" in words or "screen" in words:
        match = re.search(r"\b(\d{1,3})\s*(?:percent|%)?", words)
        if match:
            value = int(match.group(1))
            if 0 <= value <= 100:
                return set_brightness(round(value * 255 / 100))
        if "brighter" in words:
            return set_brightness(200)
        if "dimmer" in words:
            return set_brightness(60)
        return "Tell me the brightness percentage you want."

    apps = {
        "whatsapp":"whatsapp", "camera":"camera", "settings":"settings",
        "bluetooth":"bluetooth", "messages":"messages", "phone":"dialer"
    }
    if words.startswith(("open ", "launch ", "start ")):
        for word, app in apps.items():
            if word in words:
                return open_app(app)

    return "I'm offline right now. I can check battery, storage and Wi-Fi, and handle basic phone controls. General AI conversations need internet."

def ask_brain(history):
    try:
        return _openai_online(history)
    except Exception as openai_error:
        print("OpenAI unavailable:", str(openai_error)[:500])
    try:
        print("Using Groq backup.")
        return _groq_online(history)
    except Exception as groq_error:
        print("Groq backup unavailable:", str(groq_error)[:500])
    print("Using offline phone-control mode.")
    return offline_brain(history)

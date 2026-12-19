import json
import re
import time
import shutil
import subprocess
import threading
from pathlib import Path
from datetime import datetime, timedelta

FILE = Path.home() / ".config" / "bleh" / "reminders.json"
LOCK = threading.Lock()
_started = False

def _load():
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []

def _save(items):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    temp = FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.chmod(0o600)
    temp.replace(FILE)
    FILE.chmod(0o600)

def _add(when, message):
    with LOCK:
        items = _load()
        items.append({
            "id": max([x.get("id", 0) for x in items if isinstance(x, dict)] + [0]) + 1,
            "due": when.timestamp(),
            "message": message[:300]
        })
        _save(items)

def handle_reminder_command(text):
    text = text.strip()
    low = text.lower()

    if any(x in low for x in ("show my reminders", "list my reminders", "what are my reminders")):
        with LOCK:
            items = _load()
        if not items:
            return "You don't have any pending reminders."
        lines = []
        for item in items:
            when = datetime.fromtimestamp(item["due"]).strftime("%d %b, %H:%M")
            lines.append(f'{item["id"]}. {item["message"]} — {when}')
        return "Your pending reminders:\n" + "\n".join(lines)

    if low in ("cancel all reminders", "delete all reminders", "clear my reminders"):
        with LOCK:
            _save([])
        return "All pending reminders have been cancelled."

    match = re.search(r"\b(?:cancel|delete|remove)\s+reminder\s+(\d+)\b", low)
    if match:
        number = int(match.group(1))
        with LOCK:
            items = _load()
            kept = [x for x in items if x.get("id") != number]
            if len(kept) == len(items):
                return "I couldn't find that reminder."
            _save(kept)
        return f"Reminder {number} cancelled."

    if not re.search(r"\bremind me\b", low):
        return None

    match = re.search(
        r"\bremind me in\s+(\d+)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)\s+(?:to\s+)?(.+)",
        text, re.I
    )
    if match:
        amount = int(match.group(1))
        unit = match.group(2).lower()
        message = match.group(3).strip(" .")
        if amount <= 0 or amount > 100000 or not message:
            return "Please give me a valid reminder and time."
        if unit.startswith(("sec",)):
            delta = timedelta(seconds=amount)
        elif unit.startswith(("min",)):
            delta = timedelta(minutes=amount)
        else:
            delta = timedelta(hours=amount)
        _add(datetime.now() + delta, message)
        return f"Reminder set. I'll remind you to {message} in {amount} {unit}."

    match = re.search(r"\bremind me at\s+(\d{1,2}):(\d{2})\s+(?:to\s+)?(.+)", text, re.I)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        message = match.group(3).strip(" .")
        if hour > 23 or minute > 59 or not message:
            return "Please give me a valid time in 24-hour format, like 18:30."
        now = datetime.now()
        due = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if due <= now:
            due += timedelta(days=1)
        _add(due, message)
        return "Reminder set for " + due.strftime("%H:%M") + ": " + message

    return "Try: remind me in 20 minutes to charge my phone, or remind me at 18:30 to study."

def _notify(message, number):
    command = shutil.which("termux-notification")
    if not command:
        print("BLEH reminder due:", message, "(Termux:API notification command unavailable)")
        return
    try:
        subprocess.run(
            [command, "--title", "BLEH Reminder", "--content", message,
             "--id", str(7000 + number), "--priority", "high"],
            timeout=15, capture_output=True, text=True
        )
    except Exception as exc:
        print("Reminder notification error:", exc)

def _monitor():
    while True:
        try:
            due = []
            now = time.time()
            with LOCK:
                items = _load()
                pending = []
                for item in items:
                    if isinstance(item, dict) and item.get("due", now + 1) <= now:
                        due.append(item)
                    else:
                        pending.append(item)
                if due:
                    _save(pending)
            for item in due:
                _notify(str(item.get("message", "Your reminder is due.")), item.get("id", 1))
        except Exception as exc:
            print("Reminder monitor warning:", exc)
        time.sleep(5)

def start_reminder_monitor():
    global _started
    if _started:
        return
    _started = True
    thread = threading.Thread(target=_monitor, daemon=True, name="BLEH-reminders")
    thread.start()


from phone_tools import device_status


# BLEH_DAILY_BRIEFING_V1
def handle_briefing_command(text):
    low = text.lower().strip(" .!?")
    triggers = (
        "daily briefing", "morning briefing", "give me my briefing",
        "give me a briefing", "phone briefing", "how is my phone doing",
        "how's my phone doing", "phone report", "daily report"
    )
    if not any(x in low for x in triggers):
        return None

    now = datetime.now()
    lines = [
        "Here's your BLEH daily briefing.",
        now.strftime("Today is %A, %d %B %Y. The time is %H:%M."),
        "Phone status:",
        device_status()
    ]

    try:
        with LOCK:
            items = _load()
        valid = [x for x in items if isinstance(x, dict) and isinstance(x.get("due"), (int, float))]
        valid.sort(key=lambda x: x["due"])
        if not valid:
            lines.append("You have no pending reminders.")
        else:
            lines.append(f"You have {len(valid)} pending reminder(s).")
            next_item = valid[0]
            due = datetime.fromtimestamp(next_item["due"])
            lines.append(
                "Your next reminder is "
                + str(next_item.get("message", "a reminder"))
                + " at " + due.strftime("%H:%M on %d %B") + "."
            )
    except Exception as exc:
        lines.append("I couldn't read your reminder list: " + str(exc))

    lines.append("That's your briefing.")
    return " ".join(lines)


# BLEH_AUTO_MORNING_V1
MORNING_FILE = Path.home() / ".config" / "bleh" / "morning.json"

def _morning_settings():
    try:
        data = json.loads(MORNING_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {"enabled": True, "time": "07:00"}
    except Exception:
        return {"enabled": True, "time": "07:00"}

def _save_morning(data):
    MORNING_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp = MORNING_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.chmod(0o600)
    temp.replace(MORNING_FILE)
    MORNING_FILE.chmod(0o600)

def handle_morning_briefing_command(text):
    low = text.lower().strip(" .!?")
    low = low.replace("a.m.", "am").replace("p.m.", "pm")
    low = low.replace("a.m", "am").replace("p.m", "pm")

    if any(x in low for x in ("turn off morning briefing", "disable morning briefing", "stop morning briefing")):
        data = _morning_settings()
        data["enabled"] = False
        _save_morning(data)
        return "Automatic morning briefings are now off."

    if any(x in low for x in ("turn on morning briefing", "enable morning briefing", "start morning briefing")):
        data = _morning_settings()
        data["enabled"] = True
        _save_morning(data)
        return "Automatic morning briefings are on for " + data.get("time", "07:00") + "."

    if "morning briefing" in low and any(x in low for x in ("what time", "status", "settings")):
        data = _morning_settings()
        state = "on" if data.get("enabled", True) else "off"
        return "Your automatic morning briefing is " + state + " and set for " + data.get("time", "07:00") + "."

    match = re.search(r"(?:set|change|schedule) (?:my )?(?:(?:automatic )?morning|daily) briefing (?:for|to|at) (\d{1,2})(?::(\d{2}))?\s*(am|pm)?", low)
    if match:
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        suffix = match.group(3)
        if suffix:
            if not 1 <= hour <= 12 or minute > 59:
                return "Please give me a valid time."
            hour = hour % 12 + (12 if suffix == "pm" else 0)
        elif hour > 23 or minute > 59:
            return "Please give me a valid time in 24-hour format."
        data = _morning_settings()
        data.update({"enabled": True, "time": f"{hour:02d}:{minute:02d}"})
        _save_morning(data)
        return "Done. Your automatic morning briefing is set for " + data["time"] + "."

    return None

def _morning_monitor():
    while True:
        try:
            data = _morning_settings()
            now = datetime.now()
            target = data.get("time", "07:00")
            if data.get("enabled", True) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", target):
                if now.strftime("%H:%M") >= target and data.get("last_date") != now.strftime("%Y-%m-%d"):
                    data["last_date"] = now.strftime("%Y-%m-%d")
                    _save_morning(data)
                    message = handle_briefing_command("daily briefing")
                    if message:
                        command = shutil.which("termux-tts-speak")
                        if command:
                            subprocess.run([command, "-l", "en", "-n", "US", message],
                                           timeout=90, check=False)
                        else:
                            print("BLEH morning briefing:", message)
        except Exception as exc:
            print("Morning briefing warning:", exc)
        time.sleep(20)

# JARVIS_MEGA_MONITOR_V2
_morning_started = False
_base_start_reminder_monitor = start_reminder_monitor

def start_reminder_monitor():
    """Start one reminder monitor and one morning-briefing monitor per process."""
    global _morning_started
    _base_start_reminder_monitor()
    if not _morning_started:
        _morning_started = True
        threading.Thread(
            target=_morning_monitor, daemon=True, name="BLEH-morning-briefing"
        ).start()

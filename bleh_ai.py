import subprocess
import json
import os
import re
from pathlib import Path
from speech_input import listen
from proactive import handle_reminder_command, start_reminder_monitor, handle_briefing_command, handle_morning_briefing_command
from ai_brain import ask_brain

SYSTEM = """You are BLEH, a personal Android AI assistant.
Speak naturally, warmly, intelligently and casually.
Be helpful, honest and playful when appropriate.
Keep spoken replies clear and reasonably concise.
Use conversation context. Understand typos, slang and imperfect speech.
Never claim an action happened unless it actually succeeded.
You run on Android through Termux and can use approved phone controls.
"""

MEMORY_FILE = Path.home() / ".config" / "bleh" / "conversation.json"
MAX_MESSAGES = 40

# BLEH_PROFILE_MEMORY_V1
PROFILE_FILE = Path.home() / ".config" / "bleh" / "profile.json"

def load_profile():
    try:
        data = json.loads(PROFILE_FILE.read_text(encoding="utf-8"))
        facts = data.get("facts", [])
        return [str(x).strip() for x in facts if isinstance(x, str) and x.strip()][-50:]
    except FileNotFoundError:
        return []
    except Exception as exc:
        print("Profile memory warning:", exc)
        return []

def save_profile(facts):
    try:
        PROFILE_FILE.parent.mkdir(parents=True, exist_ok=True)
        temp = PROFILE_FILE.with_suffix(".tmp")
        temp.write_text(
            json.dumps({"version": 1, "facts": facts[-50:]}, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        os.chmod(temp, 0o600)
        os.replace(temp, PROFILE_FILE)
        os.chmod(PROFILE_FILE, 0o600)
        return True
    except Exception as exc:
        print("Profile save warning:", exc)
        return False

def memory_command(words, facts):
    text = words.strip()
    low = text.lower().strip(" .!?")

    if any(x in low for x in (
        "what do you remember", "what have you remembered",
        "what do you know about me", "show my saved memories",
        "show what you remember"
    )):
        if not facts:
            return "I don't have any long-term preferences saved yet."
        return "Here's what I've saved:\n" + "\n".join(
            f"{i+1}. {fact}" for i, fact in enumerate(facts)
        )

    if low in ("forget everything you remember", "forget all my saved memories",
               "clear my saved memories", "delete all saved preferences"):
        if save_profile([]):
            facts.clear()
            return "I've cleared your saved preferences. Your conversation history is unchanged."
        return "I couldn't update the saved preferences file."

    match = re.match(r"^(?:please )?forget (?:that )?(.+?)\s*[.!?]*$", text, re.I)
    if match:
        target = match.group(1).strip().lower()
        kept = [f for f in facts if target not in f.lower()]
        if len(kept) == len(facts):
            return "I couldn't find that in your saved preferences."
        if save_profile(kept):
            facts[:] = kept
            return "Okay, I've removed that saved preference."
        return "I couldn't update the saved preferences file."

    match = re.match(r"^(?:please )?remember (?:that )?(.+?)\s*[.!?]*$", text, re.I)
    if match:
        fact = match.group(1).strip()
        if len(fact) < 3:
            return "Tell me what you'd like me to remember."
        if len(fact) > 300:
            return "That is too long to save as one preference. Please shorten it."
        if any(x in fact.lower() for x in (
            "password", "passcode", "pin code", "api key",
            "recovery code", "private key", "credit card number"
        )):
            return "I won't save passwords, access codes, API keys or financial credentials."
        if any(f.lower() == fact.lower() for f in facts):
            return "I already have that saved."
        updated = facts + [fact]
        if save_profile(updated):
            facts[:] = updated[-50:]
            return "I'll remember that: " + fact
        return "I couldn't save that preference."

    return None


def load_memory():
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        messages = data.get("messages", [])
        if not isinstance(messages, list):
            return []
        return [
            {"role": m["role"], "content": m["content"].strip()}
            for m in messages
            if isinstance(m, dict)
            and m.get("role") in ("user", "assistant")
            and isinstance(m.get("content"), str)
            and m["content"].strip()
        ][-MAX_MESSAGES:]
    except FileNotFoundError:
        return []
    except Exception as exc:
        print("Memory load warning:", exc)
        return []

def save_memory(history):
    try:
        MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        messages = [
            {"role": m["role"], "content": m["content"]}
            for m in history
            if m.get("role") in ("user", "assistant")
            and isinstance(m.get("content"), str)
        ][-MAX_MESSAGES:]
        temp = MEMORY_FILE.with_suffix(".tmp")
        temp.write_text(
            json.dumps({"version": 1, "messages": messages},
                       ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        os.chmod(temp, 0o600)
        os.replace(temp, MEMORY_FILE)
        os.chmod(MEMORY_FILE, 0o600)
        return True
    except Exception as exc:
        print("Memory save warning:", exc)
        return False

def speak(message):
    message = str(message).strip()
    if not message:
        return
    command = __import__('shutil').which('termux-tts-speak')
    if not command:
        print('BLEH voice unavailable: termux-tts-speak is missing.')
        return
    try:
        subprocess.run([command, '-l', 'en', '-n', 'US', message],
                       stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=5, check=False)
    except subprocess.TimeoutExpired:
        print('BLEH voice unavailable: Android TTS service did not respond within 5 seconds.')
    except Exception as exc:
        print('BLEH voice error:', exc)

def main():
    # BLEH_PROACTIVE_REMINDERS_V1
    start_reminder_monitor()
    history = [{"role": "system", "content": SYSTEM}]
    restored = load_memory()
    history.extend(restored)
    profile = load_profile()
    if profile:
        history.insert(1, {
            "role": "system",
            "content": "User-approved long-term preferences and facts. Use only when relevant; do not invent or expose them unnecessarily:\n"
                       + "\n".join("- " + fact for fact in profile)
        })

    if restored:
        print("BLEH: Previous conversation memory restored.")

    speak("Hey! BLEH is ready. What's up?")

    while True:
        try:
            words = listen().strip()
            # BLEH_DAILY_BRIEFING_V1
            morning_reply = handle_morning_briefing_command(words) if words else None
            if morning_reply is not None:
                speak(morning_reply)
                continue

            briefing_reply = handle_briefing_command(words) if words else None
            if briefing_reply is not None:
                speak(briefing_reply)
                continue

            reminder_reply = handle_reminder_command(words) if words else None
            if reminder_reply is not None:
                speak(reminder_reply)
                continue

            if not words:
                speak("I didn't catch that. Try again.")
                continue

            memory_reply = memory_command(words, profile)
            if memory_reply is not None:
                history.append({"role": "user", "content": words})
                history.append({"role": "assistant", "content": memory_reply})
                if len(history) > MAX_MESSAGES + 2:
                    history = history[:2] + history[-MAX_MESSAGES:]
                save_memory(history)
                speak(memory_reply)
                continue

            if words.lower().strip(" .!?") in {
                "goodbye", "good bye", "bye", "stop", "exit",
                "shut down", "bleh stop", "stop bleh"
            }:
                save_memory(history)
                speak("See you later. BLEH signing off.")
                break

            history.append({"role": "user", "content": words})
            save_memory(history)

            answer = str(ask_brain(history) or "I couldn't form a reply.")
            history.append({"role": "assistant", "content": answer})

            if len(history) > MAX_MESSAGES + 1:
                history = [history[0]] + history[-MAX_MESSAGES:]

            save_memory(history)
            speak(answer)

        except KeyboardInterrupt:
            save_memory(history)
            speak("BLEH signing off.")
            break
        except Exception as exc:
            print("BLEH error:", str(exc))
            speak("Something went wrong. I'm still here; let's try again.")

if __name__ == "__main__":
    main()

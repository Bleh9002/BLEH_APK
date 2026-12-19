import subprocess
import datetime

def speak(message):
    print("\nBLEH:", message)
    subprocess.run(["termux-tts-speak", "-l", "en", message])

def listen():
    print("\nListening...")
    try:
        result = subprocess.run(
            ["termux-speech-to-text"],
            capture_output=True,
            text=True
        )
        text = result.stdout.strip().lower()

        if not text or "error_no_match" in text:
            return ""

        return text

    except Exception:
        return ""

def main():
    speak("Hello. I am Bleh. Your personal assistant. Say something.")

    while True:
        command = listen()

        if not command:
            speak("I didn't catch that. Try again.")
            continue

        print("YOU:", command)

        if "hello" in command or "hi" in command:
            speak("Hey. What's happening?")

        elif "your name" in command:
            speak("My name is Bleh. Your personal AI assistant.")

        elif "time" in command:
            now = datetime.datetime.now().strftime("%I:%M %p")
            speak("The time is " + now)

        elif "date" in command:
            today = datetime.datetime.now().strftime("%A %d %B %Y")
            speak("Today is " + today)

        elif "cyber" in command or "hacker" in command:
            speak("Cybersecurity mode is coming online. I can help with ethical security testing.")

        elif "stop" in command or "goodbye" in command:
            speak("See you later. Bleh signing off.")
            break

        else:
            speak("I heard you say " + command + ". My advanced AI brain is still being built.")

if __name__ == "__main__":
    main()

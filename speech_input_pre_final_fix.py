import subprocess
import json
import urllib.request
import os
import time

KEY_FILE = os.path.expanduser("~/.config/bleh/groq.env")
AUDIO_FILE = os.path.expanduser("~/bleh_input.wav")
RECORD_FILE = os.path.expanduser("~/bleh_input.aac")

def get_key():
    with open(KEY_FILE) as f:
        return f.read().strip().split("=", 1)[1]

def record_audio():
    subprocess.run(
        ["termux-microphone-record", "-q"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=5
    )

    subprocess.run(
        [
            "termux-microphone-record",
            "-f", RECORD_FILE,
            "-l", "10",
            "-r", "16000",
            "-c", "1"
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=10
    )

    time.sleep(0.5)
    deadline = time.time() + 15

    while time.time() < deadline:
        status = subprocess.run(
            ["termux-microphone-record", "-i"],
            capture_output=True,
            text=True,
            timeout=5
        )
        data = json.loads(status.stdout)

        if not data.get("isRecording", False):
            break

        time.sleep(0.5)
    else:
        raise TimeoutError("Microphone recording did not finish.")

    if not os.path.exists(RECORD_FILE) or os.path.getsize(RECORD_FILE) < 1000:
        raise RuntimeError("Recording file is missing or too small.")

    return True

def convert_audio():
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", RECORD_FILE,
            "-ar", "16000",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            AUDIO_FILE
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
        timeout=20
    )
    return True

def transcribe_audio():
    result = subprocess.run(
        [
            "curl", "-sS",
            "https://api.groq.com/openai/v1/audio/transcriptions",
            "-H", "Authorization: Bearer " + get_key(),
            "-F", "file=@" + AUDIO_FILE,
            "-F", "model=whisper-large-v3-turbo",
            "-F", "response_format=json"
        ],
        capture_output=True,
        text=True,
        timeout=60
    )

    if result.returncode != 0:
        raise RuntimeError("Groq upload failed: " + result.stderr.strip())

    data = json.loads(result.stdout)
    if "error" in data:
        raise RuntimeError(str(data["error"]))

    return data.get("text", "").strip()

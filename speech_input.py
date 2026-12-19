import subprocess, json, os, time, urllib.request, re, pty, select

KEY_FILE = os.path.expanduser("~/.config/bleh/groq.env")
AUDIO_FILE = os.path.expanduser("~/bleh_input.wav")
RECORD_FILE = os.path.expanduser("~/bleh_input.aac")

def get_key():
    with open(KEY_FILE) as f:
        value = f.read().strip()
    if "=" in value:
        value = value.split("=", 1)[1].strip()
    value = value.strip('"').strip("'")
    if not value:
        raise RuntimeError("Groq API key is empty.")
    return value

def online_available():
    try:
        urllib.request.urlopen("https://api.groq.com", timeout=4).close()
        return True
    except urllib.error.HTTPError:
        return True
    except Exception:
        return False



def record_audio():
    """Record AAC and wait for Android to finalize the file."""
    if os.path.exists(RECORD_FILE):
        os.remove(RECORD_FILE)

    subprocess.Popen(
        ["termux-microphone-record", "-f", RECORD_FILE,
         "-l", "10", "-r", "16000", "-c", "1"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    time.sleep(12)

    deadline = time.time() + 12
    while time.time() < deadline:
        if os.path.isfile(RECORD_FILE) and os.path.getsize(RECORD_FILE) > 1000:
            check = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries",
                 "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
                 RECORD_FILE],
                capture_output=True, text=True, timeout=5
            )
            try:
                if check.returncode == 0 and float(check.stdout.strip()) >= 1:
                    return True
            except (ValueError, TypeError):
                pass
        time.sleep(1)

    raise RuntimeError("AAC recording did not finalize correctly.")



def convert_audio():
    """Convert finalized AAC to 16 kHz mono WAV."""
    if not os.path.isfile(RECORD_FILE):
        raise RuntimeError("Recording file is missing.")

    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-i", RECORD_FILE, "-vn", "-ar", "16000",
         "-ac", "1", "-c:a", "pcm_s16le", AUDIO_FILE],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode or not os.path.isfile(AUDIO_FILE) or os.path.getsize(AUDIO_FILE) < 1000:
        raise RuntimeError("Audio conversion failed: " + result.stderr[-500:])
    return True


def _offline_recognition():
    try:
        result = subprocess.run(
            ["termux-speech-to-text"], capture_output=True,
            text=True, timeout=90
        )
        words = result.stdout.strip()
        if words:
            return words
    except Exception as exc:
        print("Direct offline recognition:", str(exc))

    master, slave = pty.openpty()
    proc = None
    output = []
    try:
        proc = subprocess.Popen(
            ["termux-speech-to-text", "-p"],
            stdin=slave, stdout=slave, stderr=slave, close_fds=True
        )
        os.close(slave)
        slave = None
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            ready, _, _ = select.select([master], [], [], 0.3)
            if ready:
                try:
                    chunk = os.read(master, 4096)
                    if not chunk:
                        break
                    output.append(chunk)
                except OSError:
                    break
            elif proc.poll() is not None:
                break
        if proc.poll() is None:
            proc.wait(timeout=3)
        raw = b"".join(output).decode("utf-8", "replace")
        raw = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", raw)
        lines = [line.strip() for line in raw.replace("\r","\n").splitlines() if line.strip()]
        if lines:
            return lines[-1]
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait()
        if slave is not None:
            os.close(slave)
        os.close(master)
    raise RuntimeError("Android offline speech recognition returned no transcript.")

def transcribe_audio():
    result = subprocess.run(
        ["curl", "-sS", "--max-time", "60",
         "https://api.groq.com/openai/v1/audio/transcriptions",
         "-H", "Authorization: Bearer " + get_key(),
         "-F", "file=@" + AUDIO_FILE,
         "-F", "model=whisper-large-v3-turbo",
         "-F", "response_format=json"],
        capture_output=True, text=True, timeout=65
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Groq transcription failed.")
    data = json.loads(result.stdout)
    if data.get("error"):
        raise RuntimeError(str(data["error"]))
    words = data.get("text", "").strip()
    if not words:
        raise RuntimeError("Groq returned an empty transcript.")
    return words

def listen():
    print("\nListening... Speak now.")
    if online_available():
        try:
            record_audio()
            convert_audio()
            words = transcribe_audio()
            if words:
                print("YOU:", words)
                return words
        except Exception as exc:
            print("Online voice unavailable:", str(exc))
            print("Switching to Android offline speech recognition.")
    else:
        print("Offline mode: using Android speech recognition.")
    words = _offline_recognition().strip()
    print("Offline recognition used.")
    print("YOU:", words)
    return words

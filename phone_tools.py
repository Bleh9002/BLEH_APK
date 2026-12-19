import subprocess
import json
import shutil
from pathlib import Path

APPS = {
    "whatsapp": ["am", "start", "-n", "com.whatsapp/.Main"],
    "settings": ["am", "start", "-a", "android.settings.SETTINGS"],
    "camera": ["am", "start", "-a", "android.media.action.IMAGE_CAPTURE"],
    "dialer": ["am", "start", "-a", "android.intent.action.DIAL"],
    "messages": ["am", "start", "-a", "android.intent.action.SENDTO", "-d", "smsto:"],
    "bluetooth": ["am", "start", "-a", "android.settings.BLUETOOTH_SETTINGS"]
}

def run_command(command, timeout=15):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        output = (result.stdout + "\n" + result.stderr).strip()
        if result.returncode != 0:
            return "Action failed: " + (output or "Android returned an error.")
        try:
            data = json.loads(output)
            if isinstance(data, dict) and data.get("error"):
                return "Action failed: " + str(data["error"])
        except (ValueError, TypeError):
            pass
        if any(x in output.lower() for x in ("error:", "exception:", "permission denied")):
            return "Action failed: " + output
        return output or "Android accepted the command. The resulting device state was not independently verified."
    except subprocess.TimeoutExpired:
        return "Action timed out. The phone may not have completed it."
    except Exception as exc:
        return "Action failed: " + str(exc)

def open_app(name):
    name = str(name).lower().strip()
    launched = _shizuku_open_app(name) if "_shizuku_open_app" in globals() else None
    if launched is not None and not str(launched).startswith("Couldn't open "):
        return launched
    # Preserve Shizuku, but fall back for approved apps if it cannot launch.
    if name not in APPS:
        return launched if launched is not None else "That app is not approved."
    result = run_command(APPS[name])
    if result.startswith("Android accepted"):
        return "Android accepted the request to open " + name + "."
    if launched is not None:
        return str(launched) + " Normal Android fallback: " + result
    return result

def battery_status():
    try:
        result = subprocess.run(["termux-battery-status"], capture_output=True, text=True, timeout=15)
        if result.returncode != 0:
            return "I couldn't read battery information. Check that Termux:API is installed."
        data = json.loads(result.stdout)
        report = (
            f"Battery: {data.get('percentage', 'unknown')}%. "
            f"Status: {data.get('status', 'unknown')}. "
            f"Temperature: {data.get('temperature', 'unknown')}°C. "
            f"Health: {data.get('health', 'unknown')}."
        )
        try:
            if int(data.get("percentage", 100)) <= 20:
                report += " Warning: battery is low. Consider charging soon."
        except (ValueError, TypeError):
            pass
        return report
    except Exception as exc:
        return "Battery check failed: " + str(exc)

def storage_status():
    try:
        usage = shutil.disk_usage(Path.home())
        def size(n):
            for unit in ("B", "KB", "MB", "GB", "TB"):
                if n < 1024 or unit == "TB":
                    return f"{n:.1f} {unit}"
                n /= 1024
        report = f"Termux storage: {size(usage.free)} free of {size(usage.total)} total. Used: {size(usage.used)}."
        if usage.free < 1024 ** 3:
            report += " Warning: less than 1 GB is free. Consider freeing up storage."
        return report
    except Exception as exc:
        return "Storage check failed: " + str(exc)

def wifi_status():
    try:
        result = subprocess.run(["termux-wifi-connectioninfo"], capture_output=True, text=True, timeout=12)
        if result.returncode != 0:
            return "I couldn't read Wi-Fi details. Check Termux:API permissions."
        data = json.loads(result.stdout)
        ssid = data.get("ssid", "unknown")
        ip = data.get("ip", "unknown")
        rssi = data.get("rssi", "unknown")
        if ssid in ("<unknown ssid>", "unknown", None, ""):
            return "Wi-Fi connection details are unavailable. You may not be connected, or Android may be hiding the network name."
        return f"Wi-Fi connection: {ssid}. IP address: {ip}. Signal strength: {rssi} dBm."
    except Exception as exc:
        return "Wi-Fi status check failed: " + str(exc)

def device_status():
    return "\n".join((battery_status(), storage_status(), wifi_status()))

def flashlight(state):
    if state not in ("on", "off"):
        return "Choose flashlight on or off."
    return run_command(["termux-torch", state])

def wifi_control(state):
    if state not in ("on", "off"):
        return "Choose Wi-Fi on or off."
    return run_command(["termux-wifi-enable", "true" if state == "on" else "false"])

def set_volume(level, stream="music"):
    streams = ["music", "ring", "alarm", "notification", "system"]
    if stream not in streams or type(level) is not int or not 0 <= level <= 15:
        return "Choose a volume from 0 to 15 and a supported audio stream."
    return run_command(["termux-volume", stream, str(level)])

def set_brightness(level):
    if type(level) is not int or not 0 <= level <= 255:
        return "Brightness must be between 0 and 255."
    return run_command(["termux-brightness", str(level)])


# JARVIS_PHONE_CONTROL_V1
import os as _jarvis_os
import re as _jarvis_re
import shlex as _jarvis_shlex
import shutil as _jarvis_shutil

def jarvis_adb_status():
    """Check whether this Termux session has a paired and connected Android ADB target."""
    adb = _jarvis_shutil.which("adb")
    if not adb:
        return "ADB is not installed. In Termux run: pkg install android-tools"
    try:
        r = subprocess.run([adb, "devices"], capture_output=True, text=True, timeout=8)
        rows = [x.strip() for x in r.stdout.splitlines()[1:] if x.strip()]
        online = [x.split()[0] for x in rows if len(x.split()) > 1 and x.split()[1] == "device"]
        if online:
            return "ADB connected: " + ", ".join(online)
        return "ADB installed, but no paired/connected phone target. Enable Developer options > Wireless debugging, pair this device, then connect to its displayed IP:port."
    except Exception as exc:
        return "ADB check failed: " + str(exc)

def jarvis_type_text(text):
    """Type literal text into the currently focused Android text field. Does not press Send."""
    if not isinstance(text, str) or not text.strip():
        return "No text provided."
    if len(text) > 2000:
        return "For safety, typing is limited to 2,000 characters per action."
    try:
        if _shizuku_available():
            result = _shizuku_type_text(text)
            if not result.startswith("Shizuku typing failed:"):
                return result
        adb = _jarvis_shutil.which("adb")
        if not adb:
            return "Shizuku typing was unavailable and ADB is not installed."
        check = subprocess.run([adb, "get-state"], capture_output=True, text=True, timeout=8)
        if check.returncode != 0 or "device" not in check.stdout:
            return "No connected ADB device. Pair and connect using Android Wireless debugging first."
        # Android input text uses %s for spaces; escape percent so user text stays literal.
        encoded = text.replace("%", "%25").replace(" ", "%s")
        r = subprocess.run([adb, "shell", "input", "text", _jarvis_shlex.quote(encoded)], capture_output=True, text=True, timeout=12)
        if r.returncode != 0:
            detail = (r.stderr or r.stdout).strip()[:240]
            return "Android rejected typing: " + (detail or "unknown error")
        return "Typed the text into the currently focused field. I did not press Send or Enter; review it and send manually."
    except Exception as exc:
        return "Typing failed: " + str(exc)


# JARVIS_SHIZUKU_BRIDGE_V1
# Restricted Android shell bridge. No arbitrary shell execution is exposed.
import os as _js_os
import shlex as _js_shlex
import subprocess as _js_subprocess
from pathlib import Path as _js_Path

def _shizuku_available():
    rish = _js_Path.home() / "rish"
    dex = _js_Path.home() / "rish_shizuku.dex"
    return rish.is_file() and dex.is_file() and _js_os.access(str(rish), _js_os.X_OK)

def _shizuku_run(argv, timeout=12):
    # Run a fixed, allow-listed argument vector through rish.
    if not _shizuku_available():
        return False, "Shizuku bridge files are missing or rish is not executable."
    if not isinstance(argv, (list, tuple)) or not argv or not all(isinstance(x, str) for x in argv):
        return False, "Invalid Android command."
    command = _js_shlex.join(list(argv))
    try:
        result = _js_subprocess.run(
            [str(_js_Path.home() / "rish"), "-c", command],
            capture_output=True, text=True, timeout=timeout
        )
        output = (result.stdout + "\n" + result.stderr).strip()
        if result.returncode != 0:
            return False, output[:500] or "Android shell command failed."
        if any(x in output.lower() for x in ("permission denial", "permission denied", "securityexception", "error:")):
            return False, output[:500]
        return True, output
    except _js_subprocess.TimeoutExpired:
        return False, "Shizuku command timed out."
    except Exception as exc:
        return False, "Shizuku error: " + str(exc)[:300]

def shizuku_status():
    ok, output = _shizuku_run(
        ["sh", "-c", "id && printf '\\nBLEH_MODEL=' && getprop ro.product.model"],
        timeout=12
    )
    if not ok:
        return "Shizuku is not currently available: " + output
    if "uid=" not in output or "gid=" not in output:
        return "Shizuku responded, but shell identity could not be verified."
    model = ""
    marker = "BLEH_MODEL="
    if marker in output:
        model = output.rsplit(marker, 1)[1].strip().splitlines()[0].strip()
    return "Shizuku bridge is working. Android shell identity confirmed." + (
        " Device: " + model if model else ""
    )

def shizuku_device_info():
    fields = (
        ("Manufacturer", "ro.product.manufacturer"),
        ("Model", "ro.product.model"),
        ("Android version", "ro.build.version.release"),
        ("SDK", "ro.build.version.sdk"),
    )
    lines = []
    for label, prop in fields:
        ok, value = _shizuku_run(["getprop", prop], timeout=8)
        lines.append(f"{label}: {value.strip() if ok and value.strip() else 'unavailable'}")
    return "\n".join(lines)

def shizuku_installed_apps():
    ok, output = _shizuku_run(["cmd", "package", "list", "packages", "-3"], timeout=18)
    if not ok:
        return "I couldn't list installed apps through Shizuku: " + output
    packages = sorted({line.split(":", 1)[-1].strip() for line in output.splitlines()
                       if line.strip().startswith("package:")})
    if not packages:
        return "No third-party app packages were returned."
    shown = packages[:60]
    suffix = f"\nShowing {len(shown)} of {len(packages)} apps." if len(packages) > len(shown) else ""
    return "Installed apps:\n" + "\n".join(shown) + suffix

def _shizuku_type_text(text):
    if not isinstance(text, str) or not text.strip():
        return "No text provided."
    if len(text) > 2000:
        return "For safety, typing is limited to 2,000 characters."
    encoded = text.replace("%", "%25").replace(" ", "%s").replace("\n", "%s")
    ok, output = _shizuku_run(["input", "text", encoded], timeout=12)
    if not ok:
        return "Shizuku typing failed: " + output
    return "Android accepted the text-entry command. I did not press Send or Enter; review the field and send manually."

def _shizuku_open_app(name):
    packages = {
        "whatsapp": "com.whatsapp",
        "discord": "com.discord",
        "bing": "com.microsoft.bing",
        "claude": "com.anthropic.claude",
        "tiktok": "com.zhiliaoapp.musically",
    }
    package = packages.get(str(name).lower().strip())
    if not package:
        return None
    ok, output = _shizuku_run(["monkey", "-p", package, "1"], timeout=15)
    if not ok:
        return "Couldn't open " + name + " through Shizuku: " + output
    return "Android accepted the request to launch " + name + "."

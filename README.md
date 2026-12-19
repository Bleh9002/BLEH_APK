# BLEH AI Android App

This project builds a debug Android APK through GitHub Actions.

Architecture:
- Android APK: native Android application shell and WebView.
- Dashboard: existing Python dashboard in Termux.
- AI engine: existing BLEH Python backend.
- Android controls: existing Termux API and Shizuku integrations.

The APK is not a self-contained Python application.\n\nBLEH 3.0 uses application ID `com.bleh.ai.v3` so it can be installed alongside the older BLEH app without requiring its removal or overwriting its private data. This is a side-by-side installation, not an in-place update. Keep the old app until the new one is verified.

## Requirements on the phone

1. Termux installed.
2. Existing BLEH project at ~/BLEH_AI.
3. Python and required BLEH dependencies installed.
4. dashboard_server.py working.
5. Termux external app commands enabled.

Termux configuration:
~/.termux/termux.properties

Required:
allow-external-apps=true

After changing this setting, fully close and reopen Termux.

## Backend starter

~/bleh_start.sh starts only the dashboard.
It does not launch another interactive BLEH session.

## Build

Push this repository to GitHub.
Open Actions.
Select BLEH Android APK.
Run workflow, or let a push trigger it.

Download the BLEH_AI_APK artifact.

## Important

The APK depends on Termux remaining installed and available.
It connects to 127.0.0.1:8765.
The dashboard must bind 127.0.0.1 only (verify in dashboard_server.py).
The APK does not package API credentials.

## BLEH 3.0 assistant toolkit

The AI backend includes a safe calculator, local date/time, private local notes, and a task list with completion tracking. Notes and tasks are stored in `~/.config/bleh/assistant_data.json` with owner-only file permissions. Existing chat memory, reminders, morning briefings, voice, device controls, and backups remain separate and preserved.

## Integrated BLEH backend

The Python backend now lives at the repository root:
- `dashboard_server.py` serves the local dashboard on `127.0.0.1:8765`.
- `ai_brain.py` provides the AI engine and provider fallback.
- `assistant_tools.py` provides safe local calculations, date/time, private notes, and task tracking.
- `bleh_ai.py`, `phone_tools.py`, `proactive.py`, `speech_input.py`, and `storage_manager.py` provide assistant, device, voice, reminder, and storage functions.
- `dashboard_void_violet.html` provides the dashboard interface.

The Android WebView starts the existing Termux startup script and connects to the local dashboard. API credentials must remain in private Termux configuration files and must never be committed.

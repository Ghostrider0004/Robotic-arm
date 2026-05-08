# 🤖 Voice-Controlled 5-DOF Arm Agent

A Gemini AI-powered voice control system for your ESP32 robotic arm. Give commands in natural language and the agent executes them!

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements_agent.txt
```

### 2. System Requirements
- **Microphone** — for voice input
- **Speakers** — for TTS feedback
- **Google Gemini API Key** — already configured in `arm_agent.py`

### 3. First Run
```bash
python arm_agent.py
```

The agent will start listening for voice commands.

---

## How It Works

1. **Voice Input** — Say a command (e.g., "Hi to the robot")
2. **Gemini Processing** — AI understands intent and picks the right session
3. **Tool Execution** — Calls `arm_controller.py` to play the session
4. **Voice Feedback** — Agent speaks the result back to you

---

## Available Tools

| Tool | Description | Example |
|------|-------------|---------|
| `play_arm_session` | Execute a recorded session | "Play the hi session" |
| `list_arm_sessions` | Show available sessions | "What can you do?" |
| `get_arm_status` | Check arm status | "Are you ready?" |

---

## Recording New Sessions

First, record a session with the controller:

```bash
python arm_controller.py control --port COM5 --record my_action.json
```

Then reference it in voice commands:
```
"Play my_action"
```

---

## Example Commands

- **"Hi to the robot"** → Plays `session.json` greeting
- **"Wave your arm"** → Looks for `wave_session.json`
- **"What sessions do you have?"** → Lists available recordings
- **"Show me what you can do"** → Recommends actions
- **"Quit"** → Stops the agent

---

## Troubleshooting

### Microphone not working
- Check `Settings → Privacy → Microphone` (Windows)
- Install PyAudio: `pip install pyaudio`

### No arm response
- Verify ESP32 is on COM5 (or update `ESP32_PORT` in script)
- Run `python arm_controller.py ports` to check
- Ensure `session.json` exists in the directory

### Speech recognition fails
- Speak clearly and wait for "Listening..." prompt
- Reduce background noise
- Check internet connection (Google Speech-to-Text requires it)

### TTS not working
- TTS is optional; the agent still works without it
- Try: `pip install --upgrade pyttsx3`

---

## API Key Security

The Gemini API key is embedded in `arm_agent.py`. For production, consider:

```python
# Better approach: use .env file
from dotenv import load_dotenv
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
```

Then create `.env`:
```
GEMINI_API_KEY=your_key_here
```

---

## Architecture

```
User Voice Input
    ↓
speech_recognition (Google STT)
    ↓
Gemini LLM (processes intent)
    ↓
Tool Selection (play_session, list, status)
    ↓
arm_controller.py execution
    ↓
pyttsx3 (TTS feedback)
    ↓
User hears response
```

Enjoy your voice-controlled robot!

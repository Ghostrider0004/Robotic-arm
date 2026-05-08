#!/usr/bin/env python3
"""
Voice-Controlled 5-DOF Arm Agent
Integrates Gemini AI with speech recognition and TTS to control the robotic arm
"""

import os
import json
import subprocess
import sys
import pyttsx3
import speech_recognition as sr
from pathlib import Path
from datetime import datetime

# Suppress TensorFlow warnings if installed
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

try:
    import google.generativeai as genai
except ImportError:
    sys.exit("❌ google-generativeai not installed — run: pip install google-generativeai")

# ─── Configuration ────────────────────────────────────────────────────────────

GEMINI_API_KEY = "AIzaSyAiMKQ2C5_Ni5XCvNE0kwp60dLnn7kRphI"
ESP32_PORT = "COM5"
SESSION_DIR = Path(".")
CONTROLLER_SCRIPT = "arm_controller.py"

# ─── TTS Setup ───────────────────────────────────────────────────────────────

def init_tts():
    engine = pyttsx3.init()
    engine.setProperty('rate', 150)  # Speed
    engine.setProperty('volume', 0.9)  # Volume
    return engine

# ─── Speech Recognition ──────────────────────────────────────────────────────

def listen_for_command() -> str:
    """Capture voice input and convert to text"""
    recognizer = sr.Recognizer()
    
    with sr.Microphone() as source:
        print("\n🎤 Listening... (speak now)")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        
        try:
            audio = recognizer.listen(source, timeout=10)
            text = recognizer.recognize_google(audio)
            print(f"🗣️  You said: {text}")
            return text.lower()
        except sr.UnknownValueError:
            print("❌ Could not understand audio")
            return ""
        except sr.RequestError as e:
            print(f"❌ Speech recognition error: {e}")
            return ""
        except Exception as e:
            print(f"❌ Error: {e}")
            return ""

# ─── Robot Controller ────────────────────────────────────────────────────────

def play_session(session_file: str) -> bool:
    """Run arm controller to play a recorded session"""
    session_path = SESSION_DIR / session_file
    
    if not session_path.exists():
        print(f"❌ Session file not found: {session_path}")
        return False
    
    try:
        print(f"▶️  Playing session: {session_file}")
        result = subprocess.run(
            [sys.executable, CONTROLLER_SCRIPT, "play", str(session_path), "--port", ESP32_PORT],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            print("✅ Session played successfully")
            return True
        else:
            print(f"❌ Playback failed: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Playback timed out")
        return False
    except Exception as e:
        print(f"❌ Error playing session: {e}")
        return False

def list_sessions() -> list:
    """List available recorded sessions"""
    sessions = list(SESSION_DIR.glob("session*.json"))
    return [f.name for f in sessions]

def get_arm_status() -> str:
    """Get current arm status"""
    return "5-DOF robotic arm ready on COM5. Available sessions: " + ", ".join(list_sessions())

# ─── Tool Functions for Gemini ───────────────────────────────────────────────

def execute_tool(tool_name: str, *args) -> str:
    """Execute a tool/function that Gemini can call"""
    if tool_name == "play_arm_session":
        session = args[0] if args else "session.json"
        success = play_session(session)
        return f"Played session {session}: {'Success' if success else 'Failed'}"
    
    elif tool_name == "list_arm_sessions":
        sessions = list_sessions()
        return f"Available sessions: {', '.join(sessions) if sessions else 'None'}"
    
    elif tool_name == "get_arm_status":
        return get_arm_status()
    
    else:
        return f"Unknown tool: {tool_name}"

# ─── Gemini Agent Setup ──────────────────────────────────────────────────────

def setup_gemini_agent():
    """Initialize Gemini with tools for arm control"""
    genai.configure(api_key=GEMINI_API_KEY)
    
    # Define tools that Gemini can use
    tools = [
        {
            "name": "play_arm_session",
            "description": "Play a recorded arm movement session file",
            "parameters": {
                "type": "object",
                "properties": {
                    "session_file": {
                        "type": "string",
                        "description": "Name of the session file (e.g., 'session.json', 'hi_session.json')"
                    }
                },
                "required": ["session_file"]
            }
        },
        {
            "name": "list_arm_sessions",
            "description": "List all available recorded arm sessions",
            "parameters": {"type": "object", "properties": {}}
        },
        {
            "name": "get_arm_status",
            "description": "Get current status of the robotic arm",
            "parameters": {"type": "object", "properties": {}}
        }
    ]
    
    model = genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        tools=tools,
        system_instruction="""You are an AI assistant controlling a 5-DOF robotic arm. 
You can play recorded movement sessions to make the arm perform actions like waving, greeting, or picking up objects.
When users ask you to do something with the arm, use the available tools to execute the action.
Be friendly and provide clear feedback about what the arm is doing.
If the user asks about sessions, list them first and recommend the most appropriate one.
Always confirm before executing actions."""
    )
    
    return model

def process_user_input(model, user_input: str, tts_engine) -> str:
    """Send user input to Gemini and process response"""
    try:
        # Create message with tool use
        response = model.generate_content(user_input)
        
        # Handle tool calls if present
        if hasattr(response, 'tool_calls') and response.tool_calls:
            for tool_call in response.tool_calls:
                tool_name = tool_call.function.name
                args = tool_call.function.args
                print(f"\n🔧 Executing tool: {tool_name}")
                tool_result = execute_tool(tool_name, *args.values() if args else [])
                print(f"   Result: {tool_result}")
        
        # Extract text response
        if response.text:
            return response.text
        else:
            return "I'm processing your request..."
            
    except Exception as e:
        print(f"❌ Gemini error: {e}")
        return f"Error processing request: {e}"

# ─── Main Agent Loop ──────────────────────────────────────────────────────────

def main():
    print("\n" + "="*70)
    print(c(" 🤖 5-DOF ARM VOICE AGENT ", "bold", "cyan"))
    print("="*70)
    print(c(" Powered by Google Gemini + Voice Control", "grey"))
    print(c(f" Port: {ESP32_PORT}   Sessions: {len(list_sessions())}", "grey"))
    print("="*70 + "\n")
    
    # Initialize
    model = setup_gemini_agent()
    tts_engine = init_tts()
    
    print(c("✅ Agent ready! Say something like:", "green"))
    print(c("   'Hi to the robot'", "yellow"))
    print(c("   'Wave your arm'", "yellow"))
    print(c("   'Show me what you can do'", "yellow"))
    print(c("   'What sessions do you have?'", "yellow"))
    print(c("\nSay 'quit' or 'exit' to stop\n", "grey"))
    
    try:
        while True:
            # Get voice input
            user_input = listen_for_command()
            
            if not user_input:
                continue
            
            if user_input in ("quit", "exit", "stop", "bye"):
                print("\n👋 Goodbye!")
                tts_engine.say("Goodbye!")
                tts_engine.runAndWait()
                break
            
            # Process with Gemini
            print(c("\n🤖 Agent thinking...", "grey"))
            response = process_user_input(model, user_input, tts_engine)
            
            # Display and speak response
            print(c(f"\n💬 Agent: {response}\n", "cyan"))
            try:
                tts_engine.say(response)
                tts_engine.runAndWait()
            except:
                pass  # TTS might fail, but continue anyway
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Agent stopped by user")

# ─── Color Helper ─────────────────────────────────────────────────────────────

COLORS = {
    "reset":   "\033[0m",
    "bold":    "\033[1m",
    "cyan":    "\033[96m",
    "green":   "\033[92m",
    "yellow":  "\033[93m",
    "grey":    "\033[90m",
}

def c(text, *codes):
    return "".join(COLORS.get(k, "") for k in codes) + str(text) + COLORS["reset"]

# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    main()

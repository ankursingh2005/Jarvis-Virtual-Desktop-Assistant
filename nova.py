# nova.py - NOVA AI Assistant (Clean Version)

from openai import OpenAI
from groq import Groq
from config import OPENAI_API_KEY, GROQ_API_KEY, AI_PROVIDER
from voice import speak, listen
from browser import handle_browser_command
import datetime
import threading
import requests

# ── AI Clients ──────────────────────────────────────────
openai_client = OpenAI(api_key=OPENAI_API_KEY)
groq_client = Groq(api_key=GROQ_API_KEY)

# ── State ───────────────────────────────────────────────
conversation_history = []
current_provider = AI_PROVIDER

# ── System Prompt ────────────────────────────────────────
NOVA_SYSTEM_PROMPT = """You are NOVA, a smart, friendly and helpful personal AI assistant for Sumit sir.
You help with:
- Answering any questions clearly and helpfully
- Writing, explaining, and debugging code in any language
- General knowledge, advice, creative tasks
- Laptop and computer-related help
- Opening apps, websites, playing YouTube videos

Always be conversational, warm and helpful like a real assistant.
Keep answers clear and to the point.
For code requests, provide complete working examples.
Address the user as 'Sumit sir' occasionally to be personable.
Today's date: """ + datetime.datetime.now().strftime("%B %d, %Y")


# ── AI Functions ─────────────────────────────────────────
def ask_groq(user_message):
    conversation_history.append({"role": "user", "content": user_message})
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": NOVA_SYSTEM_PROMPT},
                *conversation_history
            ],
            max_tokens=1024
        )
        reply = response.choices[0].message.content
    except Exception as e:
        err = str(e)
        if "401" in err or "auth" in err.lower():
            reply = "Groq API key is invalid. Please check config.py"
        elif "429" in err:
            reply = "Groq rate limit hit. Please wait a moment."
        else:
            reply = f"Groq error: {err}"
        print(f"Groq Error: {e}")
    conversation_history.append({"role": "assistant", "content": reply})
    return reply


def ask_openai(user_message):
    conversation_history.append({"role": "user", "content": user_message})
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": NOVA_SYSTEM_PROMPT},
                *conversation_history
            ],
            max_tokens=1024
        )
        reply = response.choices[0].message.content
    except Exception as e:
        err = str(e)
        if "getaddrinfo" in err or "Connection" in err:
            reply = "Cannot connect to OpenAI. Switch to Groq."
        elif "429" in err or "quota" in err.lower():
            reply = "OpenAI quota exceeded. Type: switch to groq"
        else:
            reply = f"OpenAI error: {err}"
        print(f"OpenAI Error: {e}")
    conversation_history.append({"role": "assistant", "content": reply})
    return reply


def ask_nova(user_message):
    if current_provider == "groq":
        return ask_groq(user_message)
    else:
        return ask_openai(user_message)


# ── Weather ──────────────────────────────────────────────
def get_weather(city="Lucknow"):
    """Get real-time weather - no API key needed"""
    try:
        # Get coordinates
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1"
        geo_data = requests.get(geo_url, timeout=5).json()

        if not geo_data.get("results"):
            return None, f"Sorry Sumit sir, I could not find the city '{city}'."

        loc = geo_data["results"][0]
        lat, lon = loc["latitude"], loc["longitude"]
        city_name = loc["name"]
        country = loc.get("country", "")

        # Get weather
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            f"&current_weather=true"
            f"&hourly=relativehumidity_2m,apparent_temperature"
            f"&timezone=Asia/Kolkata"
        )
        w = requests.get(url, timeout=5).json()
        current = w["current_weather"]
        temp = current["temperature"]
        wind = current["windspeed"]
        code = current["weathercode"]
        humidity = w["hourly"]["relativehumidity_2m"][0]
        feels = w["hourly"]["apparent_temperature"][0]

        descriptions = {
            0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
            45: "Foggy", 48: "Icy fog", 51: "Light drizzle", 53: "Drizzle",
            61: "Light rain", 63: "Rain", 65: "Heavy rain",
            71: "Light snow", 73: "Snow", 80: "Rain showers",
            95: "Thunderstorm"
        }
        desc = descriptions.get(code, "Variable conditions")

        text_reply = (
            f"\n  Weather in {city_name}, {country}\n"
            f"  {'─'*35}\n"
            f"  Temperature  : {temp}°C\n"
            f"  Feels like   : {feels}°C\n"
            f"  Humidity     : {humidity}%\n"
            f"  Wind speed   : {wind} km/h\n"
            f"  Condition    : {desc}\n"
        )

        voice_reply = (
            f"The current temperature in {city_name} is {temp} degrees Celsius. "
            f"It feels like {feels} degrees. "
            f"Conditions are {desc} with {humidity} percent humidity."
        )

        return voice_reply, text_reply

    except requests.exceptions.ConnectionError:
        return None, "No internet connection Sumit sir."
    except Exception as e:
        return None, f"Could not fetch weather: {str(e)}"


def is_weather_command(cmd):
    keywords = ["weather", "temperature", "temp", "forecast", "climate",
                "humid", "wind speed", "condition of weather", "mausam"]
    return any(w in cmd.lower() for w in keywords)


def extract_city(cmd):
    """Extract city name properly from weather command"""
    cmd = cmd.lower()
    # Remove weather-related filler words
    fillers = [
        "what is the", "what's the", "whats the", "tell me",
        "what about the", "what about", "how is the", "how's the",
        "temperature", "weather", "temp", "forecast", "climate",
        "condition of", "conditions in", "today", "current",
        "right now", "now", "of", "in", "at", "for", "the",
        "what is", "what's"
    ]
    city = cmd
    for f in fillers:
        city = city.replace(f, " ")
    city = " ".join(city.split()).strip()

    # If nothing left or too short, default to Lucknow
    if not city or len(city) < 2:
        return "Lucknow"
    return city.title()


# ── Core Command Handler ──────────────────────────────────
def handle_command(command, mode="text"):
    """
    mode = "text"  → print response, no auto-speak
    mode = "voice" → speak response, also print
    """
    global current_provider, conversation_history

    if not command or not command.strip():
        return None

    command = command.strip()
    cmd_lower = command.lower()

    def respond(text_msg, voice_msg=None):
        """Print always. Speak only in voice mode."""
        print(f"\nNOVA: {text_msg}\n")
        if mode == "voice":
            speak(voice_msg if voice_msg else text_msg)

    # ── Exit ──
    if cmd_lower in ["exit", "quit", "bye", "goodbye", "close", "stop"]:
        respond("Goodbye Sumit sir! Have a great day!")
        return "EXIT"

    # ── Clear memory ──
    if cmd_lower in ["clear memory", "reset", "forget everything", "clear chat"]:
        conversation_history.clear()
        respond("Memory cleared! Starting fresh.")
        return

    # ── Switch AI ──
    if "switch to groq" in cmd_lower:
        current_provider = "groq"
        respond("Switched to Groq. Free and fast!")
        return
    if "switch to openai" in cmd_lower or "switch to gpt" in cmd_lower:
        current_provider = "openai"
        respond("Switched to OpenAI GPT-4o.")
        return

    # ── Which AI ──
    if cmd_lower in ["which ai", "what ai", "who are you", "which model"]:
        respond(f"I am using {current_provider.upper()} as my brain, Sumit sir.")
        return

    # ── Weather ──
    if is_weather_command(cmd_lower):
        city = extract_city(cmd_lower)
        print(f"  Fetching weather for {city}...")
        voice_reply, text_reply = get_weather(city)
        print(text_reply)
        if mode == "voice" and voice_reply:
            speak(voice_reply)
        return

    # ── Browser / App commands ──
    browser_result = handle_browser_command(command)
    if browser_result:
        respond(browser_result)
        return

    # ── Ask AI ──
    print(f"  Thinking...")
    response = ask_nova(command)
    print(f"\nNOVA: {response}\n")
    if mode == "voice":
        speak(response)


# ── Mode Runners ─────────────────────────────────────────
def run_text_mode():
    """Text in → Text out only"""
    print("\n" + "─"*58)
    print("  TEXT MODE — Type your question and press Enter.")
    print("  Type 'exit' to quit.")
    print("─"*58 + "\n")

    while True:
        try:
            print(f"[{current_provider.upper()}] You: ", end="", flush=True)
            user_input = input().strip()
            if not user_input:
                continue
            result = handle_command(user_input, mode="text")
            if result == "EXIT":
                break
        except KeyboardInterrupt:
            print("\nGoodbye Sumit sir!")
            break


def run_voice_mode():
    """Voice in → Voice out + printed text"""
    print("\n" + "─"*58)
    print("  VOICE MODE — Speak your question. NOVA will reply.")
    print("  Say 'exit' to quit.")
    print("─"*58 + "\n")

    while True:
        try:
            print("  Listening... (speak now)")
            command = listen()

            if not command or len(command.strip()) < 2:
                speak("I did not catch that. Please try again.")
                continue

            print(f"\n  You said: {command}")
            result = handle_command(command, mode="voice")
            if result == "EXIT":
                break

        except KeyboardInterrupt:
            speak("Goodbye Sumit sir!")
            break
        except Exception as e:
            print(f"  Error: {e}")


def run_both_mode():
    """Voice in background + Text in foreground, each responds in its own way"""
    print("\n" + "─"*58)
    print("  BOTH MODE — Speak OR type anytime.")
    print("  Voice → NOVA speaks back.")
    print("  Text  → NOVA types back.")
    print("  Say or type 'exit' to quit.")
    print("─"*58 + "\n")

    stop_event = threading.Event()

    def voice_loop():
        while not stop_event.is_set():
            try:
                command = listen()
                if stop_event.is_set():
                    break
                if not command or len(command.strip()) < 2:
                    continue
                print(f"\n  [Voice] You said: {command}")
                result = handle_command(command, mode="voice")
                if result == "EXIT":
                    stop_event.set()
                    break
            except Exception:
                pass

    voice_thread = threading.Thread(target=voice_loop, daemon=True)
    voice_thread.start()

    while not stop_event.is_set():
        try:
            print(f"[{current_provider.upper()}] Type: ", end="", flush=True)
            user_input = input().strip()
            if stop_event.is_set():
                break
            if not user_input:
                continue
            result = handle_command(user_input, mode="text")
            if result == "EXIT":
                stop_event.set()
                break
        except KeyboardInterrupt:
            speak("Goodbye Sumit sir!")
            stop_event.set()
            break
        except EOFError:
            break


# ── Main ─────────────────────────────────────────────────
def run_nova():
    global current_provider

    print("\n" + "═"*58)
    print("        NOVA AI ASSISTANT")
    print(f"        Powered by: {current_provider.upper()}")
    print("═"*58)
    print()
    print("  How would you like to talk to NOVA?")
    print()
    print("  1  Voice Mode  — Speak to NOVA, NOVA speaks back")
    print("  2  Text Mode   — Type to NOVA, NOVA types back")
    print("  3  Both        — Voice speaks, Text types (separate)")
    print()
    print("═"*58)

    while True:
        choice = input("\n  Enter 1, 2 or 3: ").strip()
        if choice in ["1", "2", "3"]:
            break
        print("  Invalid. Please enter 1, 2 or 3.")

    if choice == "1":
        speak(f"Hello Sumit sir! Voice mode is on. Just speak to me.")
        run_voice_mode()

    elif choice == "2":
        speak(f"Hello Sumit sir! Text mode is on. Type your questions.")
        run_text_mode()

    elif choice == "3":
        speak(f"Hello Sumit sir! Both modes are active. Speak or type anytime.")
        run_both_mode()

    print("\n  NOVA has shut down. Goodbye Sumit sir!")


if __name__ == "__main__":
    run_nova()
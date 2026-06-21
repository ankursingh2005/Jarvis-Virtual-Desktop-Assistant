# app.py - NOVA Web Server

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from groq import Groq
from openai import OpenAI
import requests
import datetime
import webbrowser
import urllib.parse
import re
import os
import sys

# Add parent directory to path for config
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)
CORS(app)

# ── Load config ──────────────────────────────────────────
try:
    from config import OPENAI_API_KEY, GROQ_API_KEY, AI_PROVIDER
except ImportError:
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
    GROQ_API_KEY   = os.environ.get("GROQ_API_KEY", "")
    AI_PROVIDER    = "groq"

groq_client   = Groq(api_key=GROQ_API_KEY)
openai_client = OpenAI(api_key=OPENAI_API_KEY)

conversation_history = []
current_provider = AI_PROVIDER

NOVA_SYSTEM_PROMPT = """You are NOVA, a powerful and friendly AI assistant — like a combination of Google, ChatGPT, Gemini, and Claude.
You help with:
- Answering any question accurately with up-to-date knowledge
- Writing, explaining, and debugging code in any programming language
- General knowledge, science, math, history, geography
- Creative writing, stories, poems
- Giving advice, recommendations
- Explaining complex topics simply
- Solving problems step by step

Be thorough, accurate, and helpful. Format code with proper markdown. 
Use bullet points and structure when it helps clarity.
Be conversational and warm. Address user as 'Sumit sir' occasionally.
Today's date: """ + datetime.datetime.now().strftime("%B %d, %Y")


# ── Weather ──────────────────────────────────────────────
def get_weather(city="Lucknow"):
    try:
        geo = requests.get(
            f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1",
            timeout=5
        ).json()
        if not geo.get("results"):
            return None
        loc = geo["results"][0]
        lat, lon = loc["latitude"], loc["longitude"]
        city_name = loc["name"]
        country = loc.get("country", "")
        w = requests.get(
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            f"&current_weather=true"
            f"&hourly=relativehumidity_2m,apparent_temperature"
            f"&timezone=Asia/Kolkata",
            timeout=5
        ).json()
        cur = w["current_weather"]
        temp = cur["temperature"]
        wind = cur["windspeed"]
        code = cur["weathercode"]
        humidity = w["hourly"]["relativehumidity_2m"][0]
        feels = w["hourly"]["apparent_temperature"][0]
        descs = {
            0:"Clear sky",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",
            45:"Foggy",51:"Light drizzle",53:"Drizzle",61:"Light rain",
            63:"Rain",65:"Heavy rain",71:"Light snow",73:"Snow",
            80:"Rain showers",95:"Thunderstorm"
        }
        desc = descs.get(code, "Variable conditions")
        return {
            "city": city_name, "country": country,
            "temp": temp, "feels": feels,
            "humidity": humidity, "wind": wind, "desc": desc
        }
    except:
        return None


def is_weather_cmd(cmd):
    return any(w in cmd.lower() for w in ["weather","temperature","temp","forecast","mausam","garmi","sardi"])

def extract_city(cmd):
    patterns = [
        r"(?:weather|temperature|temp|forecast)\s+(?:in|of|at|for)\s+([a-z\s]+?)(?:\s+today|\s+now|$)",
        r"(?:in|of|at|for)\s+([a-z\s]+?)\s+(?:weather|temperature|temp|today|now)",
    ]
    for p in patterns:
        m = re.search(p, cmd.lower())
        if m:
            city = m.group(1).strip()
            for w in ["nova","hey","ok","okay","hello"]:
                city = city.replace(w,"").strip()
            if len(city) > 1:
                return city.title()
    return "Lucknow"

def is_youtube_cmd(cmd):
    return "youtube" in cmd.lower() or ("play" in cmd.lower() and any(w in cmd.lower() for w in ["song","music","video","movie"]))

def extract_youtube_query(cmd):
    cmd = cmd.lower()
    for kw in ["play ", "search for ", "play song ", "play movie ", "open youtube and play "]:
        if kw in cmd:
            q = cmd.split(kw, 1)[-1].replace("on youtube","").replace("youtube","").strip()
            return q
    return cmd.replace("youtube","").replace("play","").strip()


# ── AI ───────────────────────────────────────────────────
def ask_ai(message, provider=None):
    global current_provider
    p = provider or current_provider
    conversation_history.append({"role": "user", "content": message})
    try:
        if p == "groq":
            r = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role":"system","content":NOVA_SYSTEM_PROMPT}] + conversation_history,
                max_tokens=2048
            )
            reply = r.choices[0].message.content
        else:
            r = openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role":"system","content":NOVA_SYSTEM_PROMPT}] + conversation_history,
                max_tokens=2048
            )
            reply = r.choices[0].message.content
    except Exception as e:
        reply = f"Error: {str(e)}"
    conversation_history.append({"role": "assistant", "content": reply})
    return reply


# ── Routes ───────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    global current_provider
    data = request.json
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"reply": "Please say something!", "type": "text"})

    cmd = message.lower()

    # Weather
    if is_weather_cmd(cmd):
        city = extract_city(cmd)
        wd = get_weather(city)
        if wd:
            reply = (
                f"### Weather in {wd['city']}, {wd['country']}\n"
                f"| | |\n|---|---|\n"
                f"| 🌡️ Temperature | **{wd['temp']}°C** |\n"
                f"| 🤔 Feels like | {wd['feels']}°C |\n"
                f"| 💧 Humidity | {wd['humidity']}% |\n"
                f"| 💨 Wind speed | {wd['wind']} km/h |\n"
                f"| 🌤️ Condition | {wd['desc']} |"
            )
            return jsonify({"reply": reply, "type": "weather"})
        else:
            return jsonify({"reply": f"Could not find weather for that city. Try being more specific.", "type": "text"})

    # YouTube
    if is_youtube_cmd(cmd):
        query = extract_youtube_query(cmd)
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
        webbrowser.open(url)
        return jsonify({"reply": f"Opening YouTube for: **{query}** 🎵", "type": "action", "url": url})

    # Open websites
    if cmd.startswith("open "):
        site = cmd.replace("open ", "").strip()
        sites = {
            "youtube": "https://youtube.com", "google": "https://google.com",
            "facebook": "https://facebook.com", "instagram": "https://instagram.com",
            "whatsapp": "https://web.whatsapp.com", "gmail": "https://mail.google.com",
            "github": "https://github.com", "netflix": "https://netflix.com",
            "amazon": "https://amazon.in", "flipkart": "https://flipkart.com"
        }
        if site in sites:
            webbrowser.open(sites[site])
            return jsonify({"reply": f"Opening {site.title()} in your browser! 🌐", "type": "action"})

    # Switch AI
    if "switch to groq" in cmd:
        current_provider = "groq"
        return jsonify({"reply": "Switched to **Groq (LLaMA 3.3)** — free and fast! ⚡", "type": "text"})
    if "switch to openai" in cmd or "switch to gpt" in cmd:
        current_provider = "openai"
        return jsonify({"reply": "Switched to **OpenAI GPT-4o** 🤖", "type": "text"})

    # Clear memory
    if any(x in cmd for x in ["clear memory","reset chat","forget everything","clear chat"]):
        conversation_history.clear()
        return jsonify({"reply": "Memory cleared! Fresh start 🧹", "type": "text"})

    # Ask AI
    reply = ask_ai(message)
    return jsonify({"reply": reply, "type": "text"})

@app.route("/status")
def status():
    return jsonify({"provider": current_provider, "messages": len(conversation_history)})

@app.route("/clear", methods=["POST"])
def clear():
    conversation_history.clear()
    return jsonify({"status": "cleared"})


if __name__ == "__main__":
    print("\n" + "═"*50)
    print("   NOVA AI ASSISTANT — Web App")
    print("═"*50)
    print("   Opening browser automatically...")
    print("   URL: http://localhost:5000")
    print("   Press Ctrl+C to stop NOVA")
    print("═"*50 + "\n")
    import threading
    def open_browser():
        import time
        time.sleep(1.2)
        webbrowser.open("http://localhost:5000")
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(debug=False, port=5000)

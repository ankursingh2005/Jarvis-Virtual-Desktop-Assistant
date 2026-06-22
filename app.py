# app.py - NOVA Web Server with Suggestions + Silaris Section

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from groq import Groq
from openai import OpenAI
import requests, datetime, webbrowser, urllib.parse, re, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)
CORS(app)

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
- Answering any question accurately and thoroughly
- Writing, explaining, and debugging code in any language
- General knowledge, science, math, history, geography
- Creative writing, stories, poems
- Advice, recommendations, analysis
- Explaining complex topics simply

IMPORTANT: After every response, you MUST add a "suggestions" section at the very end.
Format it EXACTLY like this (always at the end, always 3 suggestions):

---SUGGESTIONS---
1. [Short follow-up question or next step]
2. [Related topic to explore]
3. [Actionable thing user can do next]
---END---

Be thorough, accurate, and helpful. Format code with markdown.
Use bullet points and structure when it helps clarity.
Be conversational and warm. Address user as 'Sumit sir' occasionally.
Today's date: """ + datetime.datetime.now().strftime("%B %d, %Y")

SILARIS_INFO = """
Silaris Informations Pvt. Ltd. is India's leading Digital BPO company specializing in the BFSI (Banking, Financial Services & Insurance) vertical.

**Company Overview:**
- **Full Name:** Silaris Informations Private Limited
- **Founded:** October 17, 2011 (formerly Sarva Servicescape Pvt. Ltd.)
- **Type:** Private Limited Company (Unlisted)
- **CIN:** U74900DL2011PTC226321
- **Status:** Active
- **Registered with:** Registrar of Companies, Delhi

**Leadership:**
- **CEO/Director:** Ruumila Sadhu
- **Director:** Lalit Kant Chopra

**Headquarters:**
A-14/3, Naraina Industrial Area, Phase-II, Naraina, New Delhi - 110028, India

**Company Size:** 2,000–5,000+ employees

**Financial Highlights (FY 2024-25):**
- Revenue: ₹165 Crore
- Revenue CAGR: 15% (last 1 year)
- Revenue growth FY2023: +38.61%
- Profit growth FY2023: +46.97%
- Net worth growth: +39.87%
- Authorized Capital: ₹1 Crore
- Paid-up Capital: ₹45 Lakhs
- Promoter Holding: 100%

**Core Services:**
- Customer Interaction Centre (CIC) Solutions
- BFSI Outsourcing (Banking, Financial Services & Insurance)
- Telemarketing & Telesales
- Back Office Processing
- Field Support Services
- Digital Customer Interaction
- Speech Analytics
- AI-powered BPO Solutions
- Robotics Process Automation (RPA)

**Key Achievements:**
- India's No. 1 BPO in the BFSI vertical
- Secures over 50,000 families per month
- Sells over 350 million Term and Traditional Insurance per month
- Handles multilingual customer interactions

**Certifications:**
- PCIDSS Certified (Payment Card Industry Data Security Standard)
- ISO 27001:2022 Certified (Information Security Management)

**Technology Stack:**
- Artificial Intelligence (AI)
- Speech Analytics
- Robotics Process Automation
- CRM Systems
- AI-driven Chatbots
- Analytics Tools

**Business Philosophy:**
"Best Service Delivery and Customer Delight" — providing quality service aligned with client culture and philosophies at better cost efficiency.

**Mission:**
To deliver world-class outsourcing solutions by empowering people, optimizing processes, and leveraging intelligent technology — enabling clients to achieve growth, efficiency, and unmatched service outcomes.

**Website:** https://www.silaris.in
**Email:** info@silaris.in
**LinkedIn:** Silaris Informations Pvt Ltd (4,257+ followers)

**Industries Served:**
- Banking
- Insurance (Life & General)
- Financial Services
- NBFCs
- Fintech Companies
"""


def get_weather(city="Lucknow"):
    try:
        geo = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1", timeout=5).json()
        if not geo.get("results"):
            return None
        loc = geo["results"][0]
        lat, lon = loc["latitude"], loc["longitude"]
        city_name, country = loc["name"], loc.get("country","")
        w = requests.get(
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            f"&current_weather=true&hourly=relativehumidity_2m,apparent_temperature&timezone=Asia/Kolkata",
            timeout=5
        ).json()
        cur = w["current_weather"]
        temp, wind, code = cur["temperature"], cur["windspeed"], cur["weathercode"]
        humidity = w["hourly"]["relativehumidity_2m"][0]
        feels    = w["hourly"]["apparent_temperature"][0]
        descs = {0:"Clear sky",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",
                 45:"Foggy",51:"Light drizzle",53:"Drizzle",61:"Light rain",
                 63:"Rain",65:"Heavy rain",71:"Light snow",80:"Rain showers",95:"Thunderstorm"}
        return {"city":city_name,"country":country,"temp":temp,"feels":feels,
                "humidity":humidity,"wind":wind,"desc":descs.get(code,"Variable")}
    except:
        return None

def is_weather_cmd(cmd):
    return any(w in cmd.lower() for w in ["weather","temperature","temp","forecast","mausam"])

def extract_city(cmd):
    patterns = [
        r"(?:weather|temperature|temp|forecast)\s+(?:in|of|at|for)\s+([a-z\s]+?)(?:\s+today|\s+now|$)",
        r"(?:in|of|at|for)\s+([a-z\s]+?)\s+(?:weather|temperature|temp|today|now)",
    ]
    for p in patterns:
        m = re.search(p, cmd.lower())
        if m:
            city = m.group(1).strip()
            for w in ["nova","hey","ok","hello"]:
                city = city.replace(w,"").strip()
            if len(city) > 1:
                return city.title()
    return "Lucknow"

def is_youtube_cmd(cmd):
    return "youtube" in cmd.lower() or ("play" in cmd.lower())

def extract_youtube_query(cmd):
    cmd = cmd.lower()
    for kw in ["play ","search for ","open youtube and play "]:
        if kw in cmd:
            return cmd.split(kw,1)[-1].replace("on youtube","").replace("youtube","").strip()
    return cmd.replace("youtube","").replace("play","").strip()

def is_silaris_cmd(cmd):
    return any(w in cmd.lower() for w in ["silaris","silaris informations","silaris info","about silaris"])


def ask_ai(message):
    global current_provider
    conversation_history.append({"role":"user","content":message})
    try:
        if current_provider == "groq":
            r = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role":"system","content":NOVA_SYSTEM_PROMPT}]+conversation_history,
                max_tokens=2048
            )
        else:
            r = openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role":"system","content":NOVA_SYSTEM_PROMPT}]+conversation_history,
                max_tokens=2048
            )
        reply = r.choices[0].message.content
    except Exception as e:
        reply = f"Error: {str(e)}"
    conversation_history.append({"role":"assistant","content":reply})
    return reply


def parse_suggestions(raw_reply):
    """Extract suggestions from AI reply and return (clean_reply, suggestions_list)"""
    suggestions = []
    clean_reply = raw_reply

    if "---SUGGESTIONS---" in raw_reply and "---END---" in raw_reply:
        parts = raw_reply.split("---SUGGESTIONS---")
        clean_reply = parts[0].strip()
        sug_block = parts[1].split("---END---")[0].strip()
        for line in sug_block.split("\n"):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith("-")):
                text = re.sub(r"^[\d\.\-\*\s]+","",line).strip()
                if text:
                    suggestions.append(text)

    # Fallback: generate 3 generic suggestions if none found
    if not suggestions:
        suggestions = [
            "Tell me more about this topic",
            "Can you give me an example?",
            "What are the next steps?"
        ]

    return clean_reply, suggestions[:3]


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    global current_provider
    data = request.json
    message = data.get("message","").strip()
    if not message:
        return jsonify({"reply":"Please say something!","type":"text","suggestions":[]})

    cmd = message.lower()

    # Silaris info
    if is_silaris_cmd(cmd):
        suggestions = [
            "What services does Silaris offer?",
            "Who are the directors of Silaris?",
            "What is Silaris revenue and growth?"
        ]
        return jsonify({"reply": SILARIS_INFO, "type":"silaris", "suggestions": suggestions})

    # Weather
    if is_weather_cmd(cmd):
        city = extract_city(cmd)
        wd = get_weather(city)
        if wd:
            reply = (
                f"### 🌤️ Weather in {wd['city']}, {wd['country']}\n\n"
                f"| Metric | Value |\n|---|---|\n"
                f"| 🌡️ Temperature | **{wd['temp']}°C** |\n"
                f"| 🤔 Feels like | {wd['feels']}°C |\n"
                f"| 💧 Humidity | {wd['humidity']}% |\n"
                f"| 💨 Wind speed | {wd['wind']} km/h |\n"
                f"| 🌤️ Condition | {wd['desc']} |"
            )
            suggestions = [
                f"What is the weather forecast for {wd['city']} this week?",
                f"What should I wear today in {wd['city']}?",
                "Check weather in another city"
            ]
            return jsonify({"reply":reply,"type":"weather","suggestions":suggestions})
        return jsonify({"reply":"Could not find weather for that city.","type":"text","suggestions":[]})

    # YouTube
    if is_youtube_cmd(cmd):
        query = extract_youtube_query(cmd)
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
        webbrowser.open(url)
        suggestions = [
            f"Play another {query.split()[0]} song",
            "Open YouTube home page",
            "Search for a specific artist"
        ]
        return jsonify({"reply":f"🎵 Opening YouTube for: **{query}**","type":"action","suggestions":suggestions})

    # Open websites
    if cmd.startswith("open "):
        site = cmd.replace("open ","").strip()
        sites = {
            "youtube":"https://youtube.com","google":"https://google.com",
            "facebook":"https://facebook.com","instagram":"https://instagram.com",
            "whatsapp":"https://web.whatsapp.com","gmail":"https://mail.google.com",
            "github":"https://github.com","netflix":"https://netflix.com",
            "amazon":"https://amazon.in","flipkart":"https://flipkart.com",
            "silaris":"https://silaris.in","silaris website":"https://silaris.in"
        }
        if site in sites:
            webbrowser.open(sites[site])
            return jsonify({"reply":f"🌐 Opening **{site.title()}**!","type":"action","suggestions":["Open another website","Search Google for something","What else can NOVA do?"]})

    # Switch AI
    if "switch to groq" in cmd:
        current_provider = "groq"
        return jsonify({"reply":"⚡ Switched to **Groq LLaMA 3.3** — Free and fast!","type":"text","suggestions":["Ask me a question","What can you do?","Switch to OpenAI"]})
    if "switch to openai" in cmd or "switch to gpt" in cmd:
        current_provider = "openai"
        return jsonify({"reply":"🤖 Switched to **OpenAI GPT-4o**","type":"text","suggestions":["Ask me a question","What can you do?","Switch to Groq"]})

    # Clear
    if any(x in cmd for x in ["clear memory","reset chat","forget everything","clear chat"]):
        conversation_history.clear()
        return jsonify({"reply":"🧹 Memory cleared! Fresh start.","type":"text","suggestions":["Ask me anything","Tell me about Silaris","What is the weather today?"]})

    # Ask AI
    raw_reply = ask_ai(message)
    clean_reply, suggestions = parse_suggestions(raw_reply)
    return jsonify({"reply":clean_reply,"type":"text","suggestions":suggestions})


@app.route("/status")
def status():
    return jsonify({"provider":current_provider,"messages":len(conversation_history)})

@app.route("/clear", methods=["POST"])
def clear():
    conversation_history.clear()
    return jsonify({"status":"cleared"})


if __name__ == "__main__":
    print("\n" + "═"*52)
    print("   NOVA AI ASSISTANT — Web App")
    print("   URL: http://localhost:5000")
    print("   Press Ctrl+C to stop")
    print("═"*52 + "\n")
    import threading, time
    def open_browser():
        time.sleep(1.2)
        webbrowser.open("http://localhost:5000")
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(debug=False, port=5000, use_reloader=False)
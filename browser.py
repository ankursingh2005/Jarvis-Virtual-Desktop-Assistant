# browser.py - Browser & YouTube control for NOVA

import webbrowser
import urllib.parse
import subprocess
import os

def play_on_youtube(query):
    """Search YouTube for a song, movie, or video"""
    search_query = urllib.parse.quote(query)
    url = f"https://www.youtube.com/results?search_query={search_query}"
    webbrowser.open(url)
    return f"Opening YouTube for: {query}"

def open_website(url):
    """Open any website"""
    if not url.startswith("http"):
        url = "https://" + url
    webbrowser.open(url)
    return f"Opening {url}"

def open_app(app_name):
    """Open common Windows applications"""
    apps = {
        "notepad":     "notepad.exe",
        "calculator":  "calc.exe",
        "paint":       "mspaint.exe",
        "file explorer": "explorer.exe",
        "explorer":    "explorer.exe",
        "task manager":"taskmgr.exe",
        "chrome":      "chrome.exe",
        "word":        "WINWORD.EXE",
        "excel":       "EXCEL.EXE",
        "vs code":     "code",
        "vscode":      "code",
        "cmd":         "cmd.exe",
        "command prompt": "cmd.exe",
    }

    for key, exe in apps.items():
        if key in app_name.lower():
            try:
                subprocess.Popen(exe, shell=True)
                return f"Opening {key.title()}!"
            except Exception as e:
                return f"Couldn't open {key}: {e}"

    return None

def handle_browser_command(command):
    """Detect and handle browser/app commands"""
    command = command.lower().strip()

    # YouTube play commands
    if "youtube" in command and any(w in command for w in ["play", "search", "find"]):
        for keyword in ["play ", "search for ", "find ", "play song ", "play movie ", "search "]:
            if keyword in command:
                query = command.split(keyword, 1)[-1].strip()
                query = query.replace("on youtube", "").replace("youtube", "").strip()
                if query:
                    return play_on_youtube(query)
        return play_on_youtube(command.replace("youtube", "").strip())

    # Open YouTube
    if command in ["open youtube", "youtube"]:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube!"

    # Open Google
    if "open google" in command or command == "google":
        webbrowser.open("https://www.google.com")
        return "Opening Google!"

    # Google search
    if command.startswith("search ") and "youtube" not in command:
        query = command.replace("search ", "", 1).strip()
        url = f"https://www.google.com/search?q={urllib.parse.quote(query)}"
        webbrowser.open(url)
        return f"Searching Google for: {query}"

    # Open specific websites
    if command.startswith("open "):
        site = command.replace("open ", "", 1).strip()
        known_sites = {
            "facebook": "https://facebook.com",
            "instagram": "https://instagram.com",
            "twitter": "https://twitter.com",
            "whatsapp": "https://web.whatsapp.com",
            "gmail": "https://mail.google.com",
            "github": "https://github.com",
            "netflix": "https://netflix.com",
            "amazon": "https://amazon.in",
            "flipkart": "https://flipkart.com",
            "chatgpt": "https://chat.openai.com",
        }
        if site in known_sites:
            webbrowser.open(known_sites[site])
            return f"Opening {site.title()}!"

        # Try opening as app
        app_result = open_app(site)
        if app_result:
            return app_result

        # Try as website
        return open_website(site)

    return None  # Not a browser command
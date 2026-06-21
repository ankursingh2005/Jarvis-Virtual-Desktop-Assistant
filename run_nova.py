# run_nova.py - Place this in your NOVA folder and run it
import subprocess
import sys
import os

# Install flask if not already installed
try:
    import flask
except ImportError:
    print("Installing Flask...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "flask", "flask-cors"])

# Run the app
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from app import app
import webbrowser, threading, time

def open_browser():
    time.sleep(1.2)
    webbrowser.open("http://localhost:5000")

threading.Thread(target=open_browser, daemon=True).start()

print("\n" + "═"*50)
print("   NOVA AI Web App Starting...")
print("   URL: http://localhost:5000")
print("   Press Ctrl+C to stop")
print("═"*50 + "\n")

app.run(debug=False, port=5000, use_reloader=False)

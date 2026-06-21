# voice.py - Voice Input & Output for NOVA (Python 3.14 compatible)

import pyttsx3
import tempfile
import os

# Initialize voice engine
engine = pyttsx3.init()
engine.setProperty('rate', 165)
engine.setProperty('volume', 1.0)

# Set a clear voice if available
voices = engine.getProperty('voices')
for voice in voices:
    if 'english' in voice.name.lower() or 'zira' in voice.name.lower():
        engine.setProperty('voice', voice.id)
        break

def speak(text):
    """NOVA speaks the response out loud"""
    print(f"\nNOVA: {text}")
    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"[Voice output error: {e}]")

def listen():
    """Listen via microphone - works without PyAudio using sounddevice"""
    try:
        import sounddevice as sd
        import speech_recognition as sr
        import numpy as np
        import scipy.io.wavfile as wav

        print("🎙️  Listening... Speak now! (10 seconds)")
        sample_rate = 16000
        duration = 10

        # Record audio
        recording = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype='int16'
        )
        sd.wait()
        print("✅ Recording done. Processing...")

        # Save to temp WAV file
        temp_file = tempfile.mktemp(suffix='.wav')
        wav.write(temp_file, sample_rate, recording)

        # Recognize using Google
        recognizer = sr.Recognizer()
        with sr.AudioFile(temp_file) as source:
            audio = recognizer.record(source)

        os.remove(temp_file)

        text = recognizer.recognize_google(audio)
        print(f"🗣️  You said: {text}")
        return text.lower()

    except ImportError as e:
        print(f"❌ Missing module: {e}")
        print("👉 Run: pip install sounddevice scipy numpy")
        speak("Voice module not ready. Please type your command.")
        return ""

    except Exception as e:
        err = str(e)
        if "recognize" in err or "understand" in err.lower():
            speak("I didn't catch that. Please try again or type.")
        else:
            print(f"❌ Voice error: {e}")
            speak("Voice failed. Please type your command.")
        return ""
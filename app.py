import asyncio, io
import edge_tts
from flask import Flask, render_template, request, send_file, jsonify

app = Flask(__name__, template_folder=".")
MAX_CHARS = 5000

CHARS = {
    "hi": {
        "Arjun":  ("hi-IN-MadhurNeural", "-5%",  "-10Hz"),
        "Rohan":  ("hi-IN-MadhurNeural", "+0%",  "+0Hz"),
        "Kabir":  ("hi-IN-MadhurNeural", "+12%", "+5Hz"),
        "Priya":  ("hi-IN-SwaraNeural",  "-3%",  "+0Hz"),
        "Ananya": ("hi-IN-SwaraNeural",  "+8%",  "+12Hz"),
        "Meera":  ("hi-IN-SwaraNeural",  "-12%", "-3Hz"),
    },
    "en": {
        "Arjun":  ("en-IN-PrabhatNeural",    "-5%",  "-8Hz"),
        "Rohan":  ("en-US-GuyNeural",        "+0%",  "+0Hz"),
        "Kabir":  ("en-US-ChristopherNeural","+10%", "+0Hz"),
        "Priya":  ("en-IN-NeerjaNeural",     "+0%",  "+0Hz"),
        "Ananya": ("en-US-JennyNeural",      "+8%",  "+5Hz"),
        "Meera":  ("en-US-AriaNeural",       "-10%", "+0Hz"),
    },
}

def pct(base, extra):
    v = int(base.replace("%", "")) + int(extra)
    return f"{v:+d}%"

async def make_mp3(text, voice, rate, pitch):
    buf = io.BytesIO()
    async for chunk in edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    buf.seek(0)
    return buf

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/tts")
def tts():
    d = request.get_json(force=True)
    text = (d.get("text") or "").strip()
    lang = d.get("lang", "hi")
    char = d.get("char", "Rohan")
    if not text:
        return jsonify(error="Text khaali hai"), 400
    if len(text) > MAX_CHARS:
        return jsonify(error=f"Max {MAX_CHARS} characters"), 400
    if lang not in CHARS or char not in CHARS[lang]:
        return jsonify(error="Galat character"), 400
    voice, rate, pitch = CHARS[lang][char]
    rate = pct(rate, max(-50, min(50, int(d.get("speed", 0)))))
    try:
        mp3 = asyncio.run(make_mp3(text, voice, rate, pitch))
    except Exception as e:
        print("TTS ERROR:", repr(e), flush=True)
        return jsonify(error="Error: " + repr(e)[:200]), 502
    return send_file(mp3, mimetype="audio/mpeg", download_name=f"{char}.mp3")

if __name__ == "__main__":
    app.run(debug=True)

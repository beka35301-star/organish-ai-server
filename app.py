
import os
import time
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from google import genai

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024

CORS(app, resources={
    r"/api/*": {
        "origins": ["https://beka35301-star.github.io"]
    }
})

logging.basicConfig(level=logging.INFO)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
request_times = {}

@app.get("/")
def home():
    return "O'RGANISH GEMINI AI SERVER ISHLAYAPTI!"

@app.get("/health")
def health():
    return jsonify({"status": "ok"})

@app.post("/api/generate")
def generate():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return jsonify({"error": "Gemini API kaliti sozlanmagan"}), 503

    ip = request.remote_addr or "unknown"
    now = time.time()

    request_times[ip] = [
        t for t in request_times.get(ip, [])
        if now - t < 60
    ]

    if len(request_times[ip]) >= 10:
        return jsonify({"error": "Bir daqiqa kutib qayta urinib ko'ring"}), 429

    request_times[ip].append(now)

    data = request.get_json(silent=True) or {}

    subject = str(data.get("subject", "Umumiy fan"))[:100]
    topic = str(data.get("topic", "")).strip()[:500]
    grade = str(data.get("grade", "Umumiy"))[:30]
    task_type = str(data.get("type", "lesson")).lower()

    try:
        count = int(data.get("count", 5))
    except (ValueError, TypeError):
        count = 5

    count = max(1, min(count, 20))

    if not topic:
        return jsonify({"error": "Mavzuni kiriting"}), 400

    if task_type == "quiz":
        instruction = (
            f"{count} ta test tuzing. Har bir savolda "
            "A, B, C, D javoblari va bitta to'g'ri javob bo'lsin. "
            "Oxirida javoblar kalitini yozing."
        )
    else:
        instruction = (
            "Mavzuni sodda va batafsil tushuntiring. "
            "Misollar, mashqlar va xulosa qo'shing."
        )

    prompt = f"""
Siz O'RGANISH ta'lim platformasining AI o'qituvchisisiz.
Fan: {subject}
Mavzu: {topic}
Sinf: {grade}

{instruction}

O'zbek tilida, tushunarli va yoshga mos javob bering.
"""

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        answer = response.text or "Javob yaratilmadi."

        return jsonify({
            "success": True,
            "result": answer
        })

    except Exception:
        app.logger.exception("Gemini API xatosi")
        return jsonify({
            "error": "Gemini bilan bog'lanishda xatolik yuz berdi."
        }), 502


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

import os
import time
from flask import Flask, request, jsonify
from flask_cors import CORS
from anthropic import Anthropic

app = Flask(__name__)

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": ["https://beka35301-star.github.io"]
        }
    }
)

client = None
request_times = {}

@app.get("/")
def home():
    return "O‘RGANISH AI SERVER ISHLAYAPTI!"

@app.get("/health")
def health():
    return jsonify({"status": "ok"})

@app.post("/api/generate")
def generate():
    global client

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return jsonify({"error": "AI server kaliti sozlanmagan"}), 503

    # Oddiy so‘rov cheklovi
    ip = request.remote_addr or "unknown"
    now = time.time()
    request_times[ip] = [
        t for t in request_times.get(ip, [])
        if now - t < 60
    ]

    if len(request_times[ip]) >= 10:
        return jsonify({"error": "Biroz kuting va qayta urinib ko‘ring"}), 429

    request_times[ip].append(now)

    data = request.get_json(silent=True) or {}

    subject = str(data.get("subject", "Umumiy fan"))[:100]
    topic = str(data.get("topic", "")).strip()[:500]
    grade = str(data.get("grade", "Umumiy"))[:30]
    task_type = str(data.get("type", "lesson")).lower()

    try:
        count = int(data.get("count", 5))
    except (TypeError, ValueError):
        count = 5

    count = max(1, min(count, 20))

    if not topic:
        return jsonify({"error": "Mavzuni kiriting"}), 400

    if task_type == "quiz":
        instruction = (
            f"{count} ta test savoli tuzing. Har birida 4 ta "
            "javob varianti (A, B, C, D) va bitta to‘g‘ri javob bo‘lsin. "
            "Oxirida javoblar kalitini bering."
        )
    else:
        instruction = (
            "Mavzuni sodda va tushunarli o‘rgatuvchi dars shaklida "
            "tushuntiring. Misollar va qisqa xulosa qo‘shing."
        )

    prompt = f"""
Siz O‘RGANISH ta'lim platformasining yordamchi o‘qituvchisisiz.
Fan: {subject}
Mavzu: {topic}
Sinf: {grade}

{instruction}

O‘zbek tilida, aniq va yoshga mos javob yozing.
"""

    try:
        client = client or Anthropic(api_key=api_key)

        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=3000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        answer = "\n".join(
            block.text
            for block in response.content
            if block.type == "text"
        )

        return jsonify({"success": True, "result": answer})

    except Exception:
        app.logger.exception("Claude API xatosi")
        return jsonify({
            "error": "AI javob bera olmadi. Server sozlamalarini tekshiring."
        }), 502


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

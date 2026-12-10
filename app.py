import os
import io
import time

from flask import Flask, request, jsonify, render_template
from PIL import Image
from google import genai
from google.genai import types

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB

API_KEY = os.environ.get("GEMINI_API_KEY")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
DEVICE_TOKEN = os.environ.get("DEVICE_TOKEN", "change-this-token")

client = genai.Client(api_key=API_KEY) if API_KEY else None

latest_result = {
    "text": "M5 AI Study Assistant готов. Отправь учебное задание с сайта.",
    "updated": time.time(),
}


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    return jsonify(
        {
            "gemini": bool(client),
            "device_connected": False,
            "model": MODEL,
        }
    )


@app.post("/api/solve")
def solve():
    global latest_result

    if client is None:
        return jsonify(error="Не задан GEMINI_API_KEY на сервере."), 503

    if "image" not in request.files:
        return jsonify(error="Прикрепи фотографию."), 400

    question = request.form.get("question", "").strip()
    image_file = request.files["image"]

    try:
        image = Image.open(io.BytesIO(image_file.read())).convert("RGB")
    except Exception:
        return jsonify(
            error="Не удалось прочитать изображение. Попробуй JPG или PNG."
        ), 400

    prompt = (
        "Ты доброжелательный учебный помощник для школьника. "
        "Распознай задания на фотографии и помоги разобраться в них. "
        "Для домашних, тренировочных и учебных заданий: "
        "сохраняй номера заданий; решай каждое задание по шагам; "
        "показывай необходимые формулы, вычисления и объяснения простыми словами; "
        "не пропускай важные этапы; в конце каждого задания отдельно указывай "
        "«Ответ: ...». Если заданий несколько, разбери их по порядку. "
        "Для математики оформляй решение понятно, как в школьной тетради. "
        "Если часть фотографии неразборчива или условие неполное, "
        "укажи, что именно нужно переснять или уточнить, и не выдумывай условие. "
        "Отвечай по-русски, структурированно и без лишней воды. "
        "Если пользователь явно сообщает, что прямо сейчас выполняет "
        "оцениваемую контрольную или экзамен, не выдавай готовые ответы "
        "к этой работе: вместо этого объясни соответствующую тему "
        "или предложи похожий тренировочный пример. "
        f"Дополнительный запрос ученика: "
        f"{question or 'Разбери задания на фотографии.'}"
    )

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=[prompt, image],
            config=types.GenerateContentConfig(temperature=0.3),
        )
        answer = response.text or "Gemini не вернул текстовый ответ."
        latest_result = {"text": answer[:12000], "updated": time.time()}
        return jsonify(answer=answer)
    except Exception:
        app.logger.exception("GEMINI API ERROR")
        return jsonify(
            error="Не удалось получить ответ от Gemini. Открой Render → Logs, чтобы посмотреть подробности ошибки."
        ), 502


@app.get("/device/next")
def device_next():
    token = request.headers.get("X-Device-Token", "")
    if not DEVICE_TOKEN or DEVICE_TOKEN == "change-this-token" or token != DEVICE_TOKEN:
        return jsonify(error="Unauthorized"), 401

    return jsonify(latest_result)


if __name__ == "__main__":
    # Локальный запуск. Для Render используй gunicorn app:app.
    app.run(host="0.0.0.0", port=5000, debug=False)

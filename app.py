import os
import io
import json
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
latest_result = {"text": "M5 AI Study Assistant готов. Отправь учебное задание с сайта.", "updated": time.time()}

@app.get("/")
def index():
    return render_template("index.html")

@app.get("/api/status")
def status():
    return jsonify({
        "gemini": bool(client),
        "device_connected": False,
        "model": MODEL
    })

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
        return jsonify(error="Не удалось прочитать изображение. Попробуй JPG или PNG."), 400

    prompt = (
        "Ты доброжелательный учебный помощник для школьника. "
        "Помогай учиться: распознай задание на фотографии, объясни ход решения "
        "простыми словами и покажи шаги. Не помогай скрытно получать ответы "
        "во время контрольной или экзамена. Если пользователь явно сообщает, "
        "что сейчас пишет оцениваемую контрольную, предложи объяснить тему "
        "или разобрать похожий тренировочный пример вместо готовых ответов. "
        "Отвечай по-русски, структурированно и кратко. "
        f"Дополнительный вопрос ученика: {question or 'Разбери задания на фотографии.'}"
    )
    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=[prompt, image],
            config=types.GenerateContentConfig(temperature=0.3)
        )
        answer = response.text or "Gemini не вернул текстовый ответ."
        latest_result = {"text": answer[:12000], "updated": time.time()}
        return jsonify(answer=answer)
    except Exception as exc:
        return jsonify(error=f"Ошибка Gemini API: {str(exc)}"), 502

@app.get("/device/next")
def device_next():
    token = request.headers.get("X-Device-Token", "")
    if token != DEVICE_TOKEN:
        return jsonify(error="Unauthorized"), 401
    return jsonify(latest_result)

if __name__ == "__main__":
    # Для локального теста в домашней сети. Не открывай этот сервер в интернет без HTTPS и защиты.
    app.run(host="0.0.0.0", port=5000, debug=False)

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
    "text": "M5 AI готов. Отправь учебный вопрос с телефона.",
    "updated": time.time(),
}
last_device_poll = 0


def make_study_prompt(question, has_image=False):
    if has_image:
        task = "Разбери задания на приложенной фотографии и учитывай дополнительный запрос ученика."
    else:
        task = "Ответь на учебный вопрос ученика и помоги разобраться в теме."
    return (
        "Ты доброжелательный учебный помощник для школьника. "
        + task + " "
        "Объясняй простыми словами и по шагам, показывай необходимые формулы "
        "и вычисления, не пропускай важные этапы. Для математики оформляй "
        "решение понятно, как в школьной тетради. Отвечай по-русски, "
        "структурированно и без лишней воды. Если условие неполное, "
        "попроси уточнение и не выдумывай данные. "
        "Если пользователь явно сообщает, что прямо сейчас выполняет "
        "оцениваемую контрольную или экзамен, не выдавай готовые ответы "
        "к этой работе: вместо этого объясни тему или предложи похожий "
        "тренировочный пример. "
        f"Запрос ученика: {question or 'Объясни тему простыми словами.'}"
    )


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    connected = bool(last_device_poll and time.time() - last_device_poll < 20)
    return jsonify(
        {
            "gemini": bool(client),
            "device_connected": connected,
            "model": MODEL,
        }
    )


@app.post("/api/ask")
def ask():
    global latest_result
    if client is None:
        return jsonify(error="Не задан GEMINI_API_KEY на сервере."), 503

    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    if not question:
        return jsonify(error="Напиши вопрос."), 400
    if len(question) > 4000:
        return jsonify(error="Вопрос слишком длинный. Максимум 4000 символов."), 400

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=make_study_prompt(question),
            config=types.GenerateContentConfig(temperature=0.3),
        )
        answer = response.text or "Gemini не вернул текстовый ответ."
        latest_result = {"text": answer[:12000], "updated": time.time()}
        return jsonify(answer=answer)
    except Exception:
        app.logger.exception("GEMINI TEXT API ERROR")
        return jsonify(error="Не удалось получить ответ от Gemini. Проверь Render → Logs."), 502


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

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=[make_study_prompt(question, has_image=True), image],
            config=types.GenerateContentConfig(temperature=0.3),
        )
        answer = response.text or "Gemini не вернул текстовый ответ."
        latest_result = {"text": answer[:12000], "updated": time.time()}
        return jsonify(answer=answer)
    except Exception:
        app.logger.exception("GEMINI IMAGE API ERROR")
        return jsonify(
            error="Не удалось получить ответ от Gemini. Открой Render → Logs, чтобы посмотреть подробности ошибки."
        ), 502


@app.get("/device/next")
def device_next():
    global last_device_poll
    token = request.headers.get("X-Device-Token", "")
    if not DEVICE_TOKEN or DEVICE_TOKEN == "change-this-token" or token != DEVICE_TOKEN:
        return jsonify(error="Unauthorized"), 401

    last_device_poll = time.time()
    return jsonify(latest_result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

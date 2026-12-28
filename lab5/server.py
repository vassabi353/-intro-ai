import os
from flask import Flask, render_template, request
import requests

app = Flask(__name__, template_folder=".")
app.config["MAX_CONTENT_LENGTH"] = 128000


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/ask")
def ask():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "Ожидается объект JSON."}, 400
    question = data.get("question")
    temp = data.get("temperature", 0.3)
    limit = data.get("limit", 256)
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 2000:
        return {"error": "Введите от 1 до 2000 символов."}, 400
    if type(temp) not in (float, int) or not 0 <= temp <= 1 or type(limit) != int or not 16 <= limit <= 1024:
        return {"error": "Проверьте температуру и лимит токенов."}, 400

    history = data.get("history", [])
    if not isinstance(history, list) or len(history) > 8 or len(history) % 2:
        return {"error": "Ожидается до четырёх пар реплик."}, 400
    for i, item in enumerate(history):
        role = "user" if i % 2 == 0 else "assistant"
        if not isinstance(item, dict) or item.get("role") != role or not isinstance(item.get("content"), str):
            return {"error": "Неверная история."}, 400

    # Клиент не может подменить системное сообщение или адрес API.
    messages = [{"role": "system", "content": "Отвечай кратко по-русски."}]
    messages.extend({"role": m["role"], "content": m["content"][:2000]} for m in history)
    messages.append({"role": "user", "content": question.strip()})
    try:
        if data.get("provider", "ollama") == "yandex":
            answer = yandex(messages, temp, limit)
        else:
            answer = generate(messages, temp, limit)
        return {"answer": answer}
    except requests.Timeout:
        return {"error": "Модель не успела ответить. Повторите запрос."}, 504
    except (requests.RequestException, ValueError, KeyError, TypeError, IndexError, AttributeError):
        return {"error": "Проверьте запуск Ollama, наличие модели или параметры доступа к YandexGPT."}, 502


def yandex(messages, temperature, limit):
    folder, key = os.getenv("YANDEX_FOLDER_ID"), os.getenv("YANDEX_API_KEY")
    if not folder or not key:
        raise ValueError("Нет параметров YandexGPT")
    response = requests.post(
        "https://llm.api.cloud.yandex.net/foundationModels/v1/completion",
        headers={"Authorization": f"Api-Key {key}"},
        json={
            "modelUri": f"gpt://{folder}/yandexgpt/latest",
            "completionOptions": {"stream": False, "temperature": temperature, "maxTokens": str(limit)},
            "messages": [{"role": m["role"], "text": m["content"]} for m in messages],
        },
        timeout=(5, 120),
    )
    response.raise_for_status()
    result = response.json()["result"]["alternatives"][0]["message"]["text"].strip()
    if not result:
        raise ValueError("Пустой ответ")
    return result


def generate(messages, temperature=0.3, limit=256):
    """Отправляем историю одним запросом, без потока промежуточных токенов."""
    url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    response = requests.post(
        url + "/api/chat",
        json={
            "model": os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b"),
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": limit},
        },
        timeout=(5, 120),
    )
    response.raise_for_status()
    answer = response.json()["message"]["content"].strip()
    if not answer:
        raise ValueError("Пустой ответ модели")
    return answer


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)

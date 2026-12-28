from flask_sqlalchemy import SQLAlchemy
import os
import requests

db = SQLAlchemy()


class Exchange(db.Model):
    """Одна запись хранит целую пару, чтобы не сохранять неудачные запросы."""
    id = db.Column(db.Integer, primary_key=True)
    owner = db.Column(db.String(32), nullable=False, index=True)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=False)

    def messages(self):
        return [{"role": "user", "content": self.question},
                {"role": "assistant", "content": self.answer}]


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

import os
import secrets
from pathlib import Path
from uuid import uuid4

import requests
from flask import Flask, render_template, request, session
from sqlalchemy.exc import SQLAlchemyError

from models import Exchange, db, generate


def session_key(app):
    if os.getenv("FLASK_SECRET_KEY"):
        return os.environ["FLASK_SECRET_KEY"]
    directory = Path(app.instance_path)
    directory.mkdir(exist_ok=True)
    path = directory / "session.key"
    try:
        with path.open("x", encoding="ascii") as output:
            output.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return path.read_text(encoding="ascii").strip()


def create_app(database="sqlite:///chat.db"):
    app = Flask(__name__)
    app.config.update(SQLALCHEMY_DATABASE_URI=database, MAX_CONTENT_LENGTH=32000,
                      SECRET_KEY=secrets.token_hex(32) if database == "sqlite:///:memory:" else session_key(app))
    db.init_app(app)
    with app.app_context():
        db.create_all()

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        return {"error": "Ошибка базы данных. Повторите запрос."}, 500

    @app.get("/")
    def index():
        if "owner" not in session:
            session["owner"] = uuid4().hex
        session.permanent = True
        pairs = Exchange.query.filter_by(owner=session["owner"]).order_by(Exchange.id).all()
        return render_template("index.html", pairs=pairs)

    @app.post("/chat")
    def chat():
        data = request.get_json(silent=True)
        question = data.get("question") if isinstance(data, dict) else None
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 2000:
            return {"error": "Введите от 1 до 2000 символов."}, 400
        owner = session.get("owner")
        if not owner:
            return {"error": "Обновите страницу для начала диалога."}, 409
        # В контекст попадают последние четыре пары в хронологическом порядке.
        recent = Exchange.query.filter_by(owner=owner).order_by(Exchange.id.desc()).limit(4).all()
        messages = [{"role": "system", "content": "Отвечай кратко по-русски."}]
        for pair in reversed(recent):
            messages.extend(pair.messages())
        messages.append({"role": "user", "content": question.strip()})
        try:
            answer = generate(messages)
        except (requests.RequestException, KeyError, ValueError, TypeError, AttributeError):
            return {"error": "Проверьте Ollama и установленную модель."}, 502
        db.session.add(Exchange(owner=owner, question=question.strip(), answer=answer))
        db.session.commit()
        return {"answer": answer}

    @app.post("/clear")
    def clear():
        if "owner" in session:
            Exchange.query.filter_by(owner=session["owner"]).delete()
            db.session.commit()
        return {"ok": True}

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)

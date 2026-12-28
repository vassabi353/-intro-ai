import os
import httpx


async def generate(messages):
    # Один и тот же формат сообщений подходит локальной и облачной модели.
    key = os.getenv("AI_API_KEY")
    model = os.getenv("AI_MODEL") or ("gpt-4o-mini" if key else "qwen2.5:0.5b")
    data = {"messages": messages, "model": model, "stream": False}
    headers = {}
    if key:
        url = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
        headers["Authorization"] = f"Bearer {key}"
        data.update(temperature=0.3, max_tokens=384)
    else:
        url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/") + "/api/chat"
        data["options"] = {"temperature": 0.3, "num_predict": 384}

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(url, json=data, headers=headers)
        response.raise_for_status()
        result = response.json()
    message = result["choices"][0]["message"] if key else result["message"]
    answer = message["content"].strip()
    if not answer:
        raise ValueError("Пустой ответ")
    return answer

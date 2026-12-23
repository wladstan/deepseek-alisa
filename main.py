import os
import asyncio
import requests
from fastapi import FastAPI, Request

app = FastAPI()

DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

pending_answers = {}

@app.post("/")
async def main(request: Request):
    body = await request.json()
    user_text = body["request"]["original_utterance"]
    user_text_lower = user_text.strip().lower()
    session_id = body["session"]["session_id"]

    if user_text_lower in ["дальше", "готово", "ну что", "ответ", "да", "покажи", "результат"]:
        if session_id in pending_answers:
            result = pending_answers.pop(session_id)
            return {
                "version": body["version"],
                "session": body["session"],
                "response": {"end_session": False, "text": result}
            }
        else:
            return {
                "version": body["version"],
                "session": body["session"],
                "response": {"end_session": False, "text": "Я ещё думаю. Скажи 'дальше' чуть позже."}
            }

    async def fetch_deepseek():
        try:
            resp = await asyncio.to_thread(
                requests.post,
                DEEPSEEK_API_URL,
                headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}"},
                json={
                    "model": "deepseek-chat",
                    "messages": [{"role": "user", "content": user_text}],
                },
                timeout=60
            )
            data = resp.json()
            if "choices" in data and len(data["choices"]) > 0:
                pending_answers[session_id] = data["choices"][0]["message"]["content"]
            else:
                pending_answers[session_id] = "DeepSeek вернул пустой ответ."
        except Exception as e:
            print("DeepSeek error:", e)
            pending_answers[session_id] = "DeepSeek не успел ответить. Повтори вопрос."

    asyncio.create_task(fetch_deepseek())

    return {
        "version": body["version"],
        "session": body["session"],
        "response": {
            "end_session": False,
            "text": "Секунду, думаю... Скажи 'дальше', когда будет готово."
        }
    }

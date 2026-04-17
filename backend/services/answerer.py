import os
import time
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
CHAT_MODEL = os.getenv("CHAT_MODEL", "gemini-2.5-flash")
FALLBACK_CHAT_MODEL = os.getenv("FALLBACK_CHAT_MODEL", "")

SYSTEM_PROMPT = """You are a logistics document analyst. Answer the user's question ONLY using the provided document context.
If the answer is not in the context, say exactly: "Not found in document."
Do not invent or infer information not explicitly stated.
Be precise. If you find a number, date, or name — quote it exactly."""

def build_context(chunks: list[dict]) -> str:
    formatted = []
    for i, c in enumerate(chunks, 1):
        formatted.append(f"[CHUNK {i}]\n{c['text']}")
    return "\n".join(formatted)

def answer_question(question: str, context_chunks: list[dict]) -> str:
    context_str = build_context(context_chunks)
    prompt = f"Context:\n{context_str}\n\nQuestion: {question}"

    models_to_try = []
    for model_name in [CHAT_MODEL, FALLBACK_CHAT_MODEL]:
        if model_name and model_name not in models_to_try:
            models_to_try.append(model_name)

    for model_name in models_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        system_instruction=SYSTEM_PROMPT
                    )
                )
                return response.text.strip() or "Not found in document."
            except Exception as e:
                error_text = str(e)
                is_retryable = "503" in error_text or "UNAVAILABLE" in error_text or "RESOURCE_EXHAUSTED" in error_text
                if is_retryable and attempt == 0:
                    # Brief retry for temporary Gemini saturation.
                    time.sleep(1.0)
                    continue
                print(f"Gemini generation error on {model_name}: {e}")
                break

    return "Model temporarily unavailable. Please retry."

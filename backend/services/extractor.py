import os
import json
import time
from google import genai
from google.genai import types
from dotenv import load_dotenv
import tiktoken

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
CHAT_MODEL = os.getenv("CHAT_MODEL", "gemini-2.5-flash")
FALLBACK_CHAT_MODEL = os.getenv("FALLBACK_CHAT_MODEL", "")
encoding = tiktoken.get_encoding("cl100k_base")

EXTRACTION_SYSTEM_PROMPT = """Extract the following fields from the logistics document below.
Return ONLY a JSON object with these exact keys. Use null for missing fields.
Fields: shipment_id, shipper, consignee, pickup_datetime, delivery_datetime, equipment_type, mode, rate, currency, weight, carrier_name

For datetime fields, use ISO 8601 format if date/time is present.
For rate, return a number only (no currency symbols)."""

EXPECTED_KEYS = [
    "shipment_id", "shipper", "consignee", "pickup_datetime",
    "delivery_datetime", "equipment_type", "mode", "rate",
    "currency", "weight", "carrier_name"
]

STRING_FIELDS = {
    "shipment_id", "shipper", "consignee", "pickup_datetime",
    "delivery_datetime", "equipment_type", "mode", "currency",
    "weight", "carrier_name"
}

def _normalize_field_value(key: str, value):
    if value is None:
        return None
    if key == "rate":
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    if key in STRING_FIELDS:
        return str(value).strip()
    return value

def extract_structured(raw_text: str) -> dict:
    tokens = encoding.encode(raw_text, disallowed_special=())
    if len(tokens) > 100000:
        raw_text = encoding.decode(tokens[:100000])

    models_to_try = []
    for model_name in [CHAT_MODEL, FALLBACK_CHAT_MODEL]:
        if model_name and model_name not in models_to_try:
            models_to_try.append(model_name)

    for model_name in models_to_try:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=raw_text,
                    config=types.GenerateContentConfig(
                        temperature=0.0,
                        response_mime_type="application/json",
                        system_instruction=EXTRACTION_SYSTEM_PROMPT
                    )
                )
                
                content = response.text
                data = json.loads(content)
                
                clean_data = {}
                for key in EXPECTED_KEYS:
                    clean_data[key] = _normalize_field_value(key, data.get(key, None))
                    
                return clean_data
            except Exception as e:
                error_text = str(e)
                is_retryable = "503" in error_text or "UNAVAILABLE" in error_text or "RESOURCE_EXHAUSTED" in error_text
                if is_retryable and attempt == 0:
                    time.sleep(1.0)
                    continue
                print(f"Gemini json extraction error on {model_name}: {e}")
                break

    return {key: None for key in EXPECTED_KEYS}

import os
import base64
from openai import OpenAI
from config import OPENAI_API_KEY, OPENAI_MODEL, MIN_AI_CONFIDENCE

# Numeric rank for confidence comparison
_CONFIDENCE_RANK = {"high": 3, "medium": 2, "low": 1}

def _meets_threshold(confidence: str, threshold: str = MIN_AI_CONFIDENCE) -> bool:
    """Returns True if confidence is at or above the configured threshold."""
    return _CONFIDENCE_RANK.get(confidence, 0) >= _CONFIDENCE_RANK.get(threshold, 2)

def encode_image_to_base64(image_path: str):
    """Helper to convert image file to base64 string for OpenAI."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def classify_with_openai(image_path: str, categories: list) -> dict:
    # Initialize the client
    client = OpenAI(api_key=OPENAI_API_KEY)

    categories_str = "\n".join(f"- {c}" for c in categories)
    prompt = (
        "You are a document classification expert.\n"
        "Analyse this scanned document image and classify it into EXACTLY ONE "
        "of the following categories:\n\n"
        f"{categories_str}\n\n"
        "Reply in this EXACT format — no extra text, no markdown:\n"
        "CATEGORY: <exact category name from the list, or Uncategorized if none fit>\n"
        "CONFIDENCE: <high | medium | low>\n"
        "REASON: <one concise sentence>"
    )

    try:
        # Convert image to base64 string
        base64_image = encode_image_to_base64(image_path)

        # Correct OpenAI API call for Vision
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{base64_image}"
                            }
                        }
                    ],
                }
            ],
            max_tokens=300,
        )
        
        raw_text = response.choices[0].message.content.strip()
        print(f"Raw AI Response:\n{raw_text}")

    except Exception as exc:
        print(f"  [AI Error] OpenAI failed for {image_path}: {exc}")
        return {
            "category":   "Uncategorized",
            "confidence": "low",
            "reason":     str(exc),
            "accepted":   False,
        }

    # Parsing the response
    result = {
        "category":   "Uncategorized",
        "confidence": "low",
        "reason":     "",
        "accepted":   False,
    }

    for line in raw_text.splitlines():
        line = line.strip()
        if not line: continue
        
        if line.upper().startswith("CATEGORY:"):
            cat = line.split(":", 1)[1].strip()
            # Ensure the AI didn't hallucinate a category name
            result["category"] = cat if cat in categories or cat == "Uncategorized" else "Uncategorized"
        elif line.upper().startswith("CONFIDENCE:"):
            result["confidence"] = line.split(":", 1)[1].strip().lower()
        elif line.upper().startswith("REASON:"):
            result["reason"] = line.split(":", 1)[1].strip()

    result["accepted"] = _meets_threshold(result["confidence"])

    print(f"  [AI] → {result['category']}  ({result['confidence']})  "
          f"{'✓ accepted' if result['accepted'] else '✗ below threshold'}")
    return result
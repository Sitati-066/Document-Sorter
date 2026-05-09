import re
import pytesseract
from PIL import Image
from config import TESSERACT_CMD, MIN_KEYWORD_SCORE

pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

#OCR
def extract_full_text(image_path: str) -> str:
    try:
        text = pytesseract.image_to_string(Image.open(image_path))
        return text
    except Exception as exc:
        print(f"  [OCR Error] {image_path}: {exc}")
        return ""

#Keyword Classification
def classify_by_keywords(text: str, category_keywords: dict) -> dict:
    
    text_lower = text.lower()
    scores = {}

    for category, keywords in category_keywords.items():
        hit_count = sum(
            1 for kw in keywords
            if re.search(r'\b' + re.escape(kw.lower()) + r'\b', text_lower)
        )
        scores[category] = hit_count

    best_category = max(scores, key=scores.get) if scores else "Uncategorized"
    best_score    = scores.get(best_category, 0)

    if best_score < MIN_KEYWORD_SCORE:
        best_category = "Uncategorized"

    accepted = best_score >= MIN_KEYWORD_SCORE
    print(f"  [Keyword] → {best_category}  (score: {best_score})  "
          f"{'✓ accepted' if accepted else '✗ below threshold'}")

    return {
        "category": best_category,
        "score":    best_score,
        "accepted": accepted,
        "scores":   scores,
    }

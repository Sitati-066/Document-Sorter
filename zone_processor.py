"""
zone_processor.py
─────────────────────────────────────────────
Processes template-defined zones on a scanned document image.
Supports field types: text | date | amount | number | name | checkbox
Requires:  pip install opencv-python pytesseract numpy
"""
import re
import cv2
import numpy as np
import pytesseract
from config import CHECKBOX_THRESHOLD, TESSERACT_CMD

pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def load_image(image_path: str):
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Cannot load image: {image_path}")
    return img


def crop_zone(image, x: int, y: int, w: int, h: int):
    return image[y: y + h, x: x + w]


def _to_binary(cropped, thresh: int = 150):
    gray = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY)
    return binary

def extract_text_raw(cropped) -> str:
    binary = _to_binary(cropped)
    return pytesseract.image_to_string(binary, config='--psm 7').strip()


def extract_date(cropped) -> str:
    raw = extract_text_raw(cropped)
    patterns = [
        r'\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}', 
        r'\d{4}[\/\-\.]\d{2}[\/\-\.]\d{2}',          
        r'\d{1,2}\s+\w+\s+\d{4}',                    
    ]
    for pat in patterns:
        m = re.search(pat, raw)
        if m:
            return m.group()
    return raw


def extract_amount(cropped) -> str:
    raw = extract_text_raw(cropped)
    m = re.search(r'[\$£€KSh]?\s*[\d,]+\.?\d{0,2}', raw)
    return m.group().strip() if m else raw


def extract_number(cropped) -> str:
    raw = extract_text_raw(cropped)
    m = re.search(r'[\d,\.]+', raw)
    return m.group() if m else raw


def is_checkbox_marked(cropped, threshold: float = CHECKBOX_THRESHOLD) -> bool:
    gray = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
    total = binary.shape[0] * binary.shape[1]
    if total == 0:
        return False
    ratio = cv2.countNonZero(binary) / total
    return ratio > threshold

_EXTRACTORS = {
    "text":     extract_text_raw,
    "name":     extract_text_raw,
    "date":     extract_date,
    "amount":   extract_amount,
    "number":   extract_number,
    "checkbox": is_checkbox_marked,
}

def process_template_zones(image_path: str, template_config: dict) -> dict:
    img     = load_image(image_path)
    results = {}

    for field_name, props in template_config.get("fields", {}).items():
        x, y, w, h  = props["coords"]
        cropped      = crop_zone(img, x, y, w, h)
        field_type   = props.get("type", "text")
        extractor    = _EXTRACTORS.get(field_type, extract_text_raw)

        try:
            value = extractor(cropped)
            results[field_name] = value
            print(f"  [Zone] {field_name} ({field_type}) → {value!r}")
        except Exception as exc:
            print(f"  [Zone Warning] Field '{field_name}': {exc}")
            results[field_name] = None

    return results

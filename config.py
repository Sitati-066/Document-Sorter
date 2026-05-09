"""
config.py
─────────────────────────────────────────────
All project-wide settings live here.
Edit this file to match your machine and preferences.
"""
import os
from dotenv import load_dotenv

load_dotenv()
# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR    = os.path.join(BASE_DIR, "input")        # Drop scanned docs here
OUTPUT_DIR   = os.path.join(BASE_DIR, "output")       # Sorted docs go here
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")    # Saved .json templates
DATA_DIR     = os.path.join(BASE_DIR, "data")         # categories.json, keywords.json


CATEGORIES_FILE = os.path.join(DATA_DIR, "categories.json")
KEYWORDS_FILE   = os.path.join(DATA_DIR, "keywords.json")

# ── OCR (Tesseract) ───────────────────────────────────────────────────────────
# Windows default. Adjust if Tesseract is installed elsewhere.
TESSERACT_CMD = r"C:/Program Files/Tesseract-OCR/tesseract.exe"

# ── Checkbox Detection ────────────────────────────────────────────────────────
# Ratio of dark pixels above which a checkbox region is "checked"
CHECKBOX_THRESHOLD = 0.05

# ── Google Gemini AI ──────────────────────────────────────────────────────────
# Set your key here OR export as environment variable: GEMINI_API_KEY=...
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if OPENAI_API_KEY:
    print(f"Success! Found key starting with: {OPENAI_API_KEY[:5]}...")
else:
    print("Key not found. Check your variable names!")
OPENAI_MODEL = "gpt-4o-mini"
# ── Physical Bins ─────────────────────────────────────────────────────────────
# Total number of physical bins you have available
BIN_COUNT = 5

# ── Sort Priority ─────────────────────────────────────────────────────────────
# When multiple modes produce a result, the FIRST mode in this list wins.
# Options: "template"  |  "ai"  |  "keyword"
# Example: ["template", "ai", "keyword"]  → template zones are most trusted.
SORT_PRIORITY = ["template", "ai", "keyword"]

# ── Confidence Thresholds ─────────────────────────────────────────────────────
# Minimum keyword hits needed to accept a keyword match
MIN_KEYWORD_SCORE = 1

# Minimum AI confidence level to accept AI result: "high" | "medium" | "low"
MIN_AI_CONFIDENCE = "medium"

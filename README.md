# Document Sorting Machine

Automatically sorts scanned documents into labelled folders and assigns physical bin numbers using three intelligent modes.

---

## Project Structure

```
document_sorter/
├── input/                  ← Drop your scanned .jpg / .png files here
├── output/                 ← Sorted files appear here (auto-created)
│   └── reports/            ← CSV processing reports
├── templates/              ← Saved zone templates (.json)
├── data/
│   ├── categories.json     ← Category → bin mapping
│   └── keywords.json       ← Category → keyword lists
│
├── config.py               ← ★ All settings (paths, API key, bins, priority)
├── main.py                 ← ★ Run this to sort documents
│
├── ai_classifier.py        ← Google Gemini Vision classifier
├── content_processor.py    ← Full-page OCR + keyword scoring
├── zone_processor.py       ← Template zone extraction
├── template_builder.py     ← GUI tool to draw zones on a sample document
├── template_manager.py     ← Load / list / select templates
├── keyword_manager.py      ← Manage keyword categories
├── bin_router.py           ← Maps categories to physical bins
└── report_generator.py     ← CSV report + external API
```

---

## Installation

```bash
pip install google-generativeai pytesseract pillow opencv-python
```

Install [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) for Windows and update `TESSERACT_CMD` in `config.py`.

---

## Quick Start

### 1. Set your Gemini API key

In `config.py`:
```python
GEMINI_API_KEY = "your-key-here"
```
Or export it as an environment variable:
```bash
set GEMINI_API_KEY=your-key-here
```

### 2. Configure your categories and bins

```bash
python bin_router.py
```
This opens an interactive menu to set category names, bin numbers (1–5), and folder names.

### 3. (Optional) Set up keywords

```bash
python keyword_manager.py
```
Add or edit the keywords used to identify each document category.

### 4. (Optional) Create a template

If your documents have a consistent layout (e.g. a form with a date field and checkboxes):
```bash
python template_builder.py path/to/sample_document.jpg
```
- Drag boxes over regions you want to extract
- Name each field and choose its type (text / date / amount / checkbox / etc.)
- Press **s** to save the template

### 5. Sort your documents

Place all scanned images in the `input/` folder, then:
```bash
python main.py
```

Choose a mode:
- **[1] AI** — Sends each image to Gemini Vision for classification
- **[2] Template** — Extracts values from named zones on the document
- **[3] Keyword** — OCRs the full page and matches keywords
- **[4] Combined** — Uses all three in priority order (set in `config.py`)

---

## Sorting Modes

### Mode 1 — AI (Gemini Vision)
Sends the image directly to Google Gemini. Best for varied or complex documents.
- Requires a Gemini API key
- Returns category + confidence level
- Only accepted if confidence ≥ `MIN_AI_CONFIDENCE` (set in `config.py`)

### Mode 2 — Template Zones
Best when documents are standardised forms (medical records, invoices, contracts).
- Draw zones with `template_builder.py`
- Each zone can be: `text`, `date`, `amount`, `number`, `name`, or `checkbox`
- Mark a field as **"use as folder name"** to route by its extracted value
- Supports checkbox detection (checked = True / unchecked = False)

### Mode 3 — Keyword
Best as a fallback or for simple categories.
- OCRs the full document with Tesseract
- Counts keyword hits per category
- Wins if hits ≥ `MIN_KEYWORD_SCORE` (set in `config.py`)

### Mode 4 — Combined
Runs all modes in the order set by `SORT_PRIORITY` in `config.py`:
```python
SORT_PRIORITY = ["template", "ai", "keyword"]
```
The first mode to return a confident result wins.

---

## Physical Bin Output

Each document is assigned a bin number (integer, 1–BIN_COUNT). The default mapping:

| Category      | Bin | Folder        |
|---------------|-----|---------------|
| Medical       |  1  | Medical/      |
| Invoice       |  2  | Invoice/      |
| Tax           |  3  | Tax/          |
| Contract      |  4  | Contract/     |
| Uncategorized |  5  | Uncategorized/|

Change this anytime with `python bin_router.py`.

---

## Using Results in Another Program

Two options:

### Option A — Import `run_pipeline`
```python
from main import run_pipeline
from report_generator import get_results_for_external_use

raw     = run_pipeline(mode="combined", template_name="my_template")
results = get_results_for_external_use(raw)

for doc in results:
    print(doc['filename'], '→ Bin', doc['bin'])
```

### Option B — Import `get_bin_number` directly
```python
from bin_router import get_bin_number

bin_num = get_bin_number("Medical")   # → 1
```

Each result dict contains:
```python
{
    "filename":        "scan_001.jpg",
    "category":        "Medical",
    "bin":             1,              # ← use this for your physical sorter
    "sort_mode_used":  "template",
    "confidence":      "high",
    "zone_data":       {"date": "15-04-2024", "is_approved": True},
    "dest_path":       "output/Medical/15-04-2024_scan_001.jpg",
    "timestamp":       "2024-04-15T10:30:00",
}
```

---

## Configuration Reference (`config.py`)

| Setting              | Default                        | Description                              |
|----------------------|--------------------------------|------------------------------------------|
| `GEMINI_API_KEY`     | env var or string              | Google Gemini API key                    |
| `GEMINI_MODEL`       | `gemini-1.5-flash`             | Gemini model to use                      |
| `BIN_COUNT`          | `5`                            | Number of physical bins                  |
| `SORT_PRIORITY`      | `["template", "ai", "keyword"]`| Mode priority for combined mode          |
| `MIN_KEYWORD_SCORE`  | `1`                            | Min keyword hits for keyword mode        |
| `MIN_AI_CONFIDENCE`  | `"medium"`                     | Min AI confidence to accept result       |
| `CHECKBOX_THRESHOLD` | `0.05`                         | Dark-pixel ratio for checkbox detection  |
| `TESSERACT_CMD`      | Windows default path           | Path to Tesseract executable             |

import os
import glob
import shutil
from datetime import datetime

from config import INPUT_DIR, OUTPUT_DIR, SORT_PRIORITY
from ai_classifier import classify_with_openai
from content_processor import extract_full_text, classify_by_keywords
from zone_processor import process_template_zones
from template_manager import select_template_interactive, get_folder_field
from keyword_manager import load_keywords
from bin_router import (
    get_routing_info, get_all_category_names,
    load_categories, setup_bins_interactive,
)
from report_generator import (
    generate_csv_report, print_summary, get_results_for_external_use
)


def setup_output_dirs():
    cats = load_categories()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for info in cats.values():
        os.makedirs(os.path.join(OUTPUT_DIR, info['folder']), exist_ok=True)
    os.makedirs(os.path.join(OUTPUT_DIR, "reports"), exist_ok=True)


def get_input_files() -> list:
    patterns = ["*.jpg", "*.jpeg", "*.png", "*.JPG", "*.JPEG", "*.PNG"]
    files = []
    for pat in patterns:
        files.extend(glob.glob(os.path.join(INPUT_DIR, pat)))
    return sorted(set(files))  # deduplicate + sort

def _try_template_mode(file_path: str, template: dict) -> dict | None:

    if not template:
        return None

    zone_data = process_template_zones(file_path, template)
    folder_field = get_folder_field(template)
    if folder_field and zone_data.get(folder_field):
        raw_value = str(zone_data[folder_field]).strip()
        if raw_value:
            # Sanitise to be a valid folder name
            safe = "".join(c for c in raw_value if c.isalnum() or c in (' ', '-', '_')).strip()
            if safe:
                return {
                    "category":      safe,
                    "confidence":    "high",
                    "sort_mode_used": "template",
                    "zone_data":     zone_data,
                }

    return {
        "category":      None,   # caller will fall through to next mode
        "confidence":    "n/a",
        "sort_mode_used": "template",
        "zone_data":     zone_data,
    }


def _try_ai_mode(file_path: str, categories: list) -> dict | None:
    result = classify_with_openai(file_path, categories)
    if result["accepted"] and result["category"] != "Uncategorized":
        return {
            "category":       result["category"],
            "confidence":     result["confidence"],
            "sort_mode_used": "ai",
            "zone_data":      {},
        }
    return None


def _try_keyword_mode(file_path: str, keywords: dict) -> dict | None:
    text   = extract_full_text(file_path)
    result = classify_by_keywords(text, keywords)
    if result["accepted"] and result["category"] != "Uncategorized":
        return {
            "category":       result["category"],
            "confidence":     f"score:{result['score']}",
            "sort_mode_used": "keyword",
            "zone_data":      {},
        }
    return None


def process_file(
    file_path: str,
    mode: str,
    template: dict | None,
    keywords: dict,
    all_categories: list,
) -> dict:
   
    filename  = os.path.basename(file_path)
    timestamp = datetime.now().isoformat(timespec='seconds')

    print(f"\n{'─'*50}")
    print(f"  FILE: {filename}")
    print(f"{'─'*50}")

    if mode == "combined":
        priority_modes = SORT_PRIORITY          
    else:
        priority_modes = [mode]

    matched      = None
    zone_data    = {}

    for current_mode in priority_modes:
        print(f"  Trying mode: [{current_mode.upper()}]")

        if current_mode == "template":
            r = _try_template_mode(file_path, template)
            if r:
                zone_data = r.get("zone_data", {})
                if r["category"]:               
                    matched = r
                    break

        elif current_mode == "ai":
            r = _try_ai_mode(file_path, all_categories)
            if r:
                matched = r
                break

        elif current_mode == "keyword":
            r = _try_keyword_mode(file_path, keywords)
            if r:
                matched = r
                break

    # Fall back to Uncategorized
    if not matched or not matched.get("category"):
        print("  ✗  No confident match — routing to Uncategorized.")
        matched = {
            "category":       "Uncategorized",
            "confidence":     "n/a",
            "sort_mode_used": "none",
        }

    category  = matched["category"]
    routing   = get_routing_info(category)
    folder    = routing["folder"]
    bin_num   = routing["bin"]

    new_name = filename
    date_val = zone_data.get("date") or zone_data.get("invoice_date") or zone_data.get("doc_date")
    if date_val:
        safe_date = "".join(c for c in str(date_val) if c.isalnum() or c in ('-', '_')).strip()
        if safe_date:
            new_name = f"{safe_date}_{filename}"

    dest_folder = os.path.join(OUTPUT_DIR, folder)
    os.makedirs(dest_folder, exist_ok=True)
    dest_path   = os.path.join(dest_folder, new_name)

    shutil.move(file_path, dest_path)

    print(f"  ✔  Category: {category}")
    print(f"  ✔  Bin:      {bin_num}  →  {dest_path}")

    return {
        "filename":        filename,
        "original_path":   file_path,
        "category":        category,
        "bin":             bin_num,
        "sort_mode_used":  matched["sort_mode_used"],
        "confidence":      matched.get("confidence", "n/a"),
        "zone_data":       zone_data,
        "dest_path":       dest_path,
        "timestamp":       timestamp,
    }


# ── Mode selection UI ─────────────────────────────────────────────────────────

def select_mode() -> str:
    print("\n══════════════════════════════════════════════")
    print("  DOCUMENT SORTING MACHINE")
    print("══════════════════════════════════════════════")
    print("  Select sorting mode:")
    print("  [1] AI only             (Google Gemini Vision)")
    print("  [2] Template zones only (user-drawn regions)")
    print("  [3] Keyword only        (OCR + keyword match)")
    print(f"  [4] Combined            (priority: {' → '.join(SORT_PRIORITY)})")
    print("  ─────────────────────────────────────────────")
    print("  [5] Setup bins & categories")
    print("  [6] Manage keywords")
    print("  [7] Exit")
    print("══════════════════════════════════════════════")

    choice = input("\nYour choice: ").strip()
    return {
        "1": "ai",
        "2": "template",
        "3": "keyword",
        "4": "combined",
        "5": "setup_bins",
        "6": "setup_keywords",
        "7": "exit",
    }.get(choice, "exit")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    mode = select_mode()

    if mode == "setup_bins":
        from bin_router import setup_bins_interactive
        setup_bins_interactive()
        return

    if mode == "setup_keywords":
        from keyword_manager import edit_keywords_interactive
        edit_keywords_interactive()
        return

    if mode == "exit":
        print("  Goodbye.")
        return

    # ── Load resources ──────────────────────────────────────────────────────
    keywords       = load_keywords()
    all_categories = get_all_category_names()

    template = None
    if mode in ("template", "combined"):
        print("\nTemplate selection (used for zone extraction):")
        template = select_template_interactive()
        if mode == "template" and not template:
            print("  No template selected — nothing to do in template-only mode.")
            return

    # ── Collect input files ─────────────────────────────────────────────────
    setup_output_dirs()
    input_files = get_input_files()

    if not input_files:
        print(f"\n  No image files found in:  {INPUT_DIR}")
        print("  Place .jpg or .png scans there and run again.")
        return

    print(f"\n  Found {len(input_files)} document(s) to process.")
    print(f"  Mode: {mode.upper()}")
    if template:
        print(f"  Template: {template.get('name', 'unnamed')}")

    confirm = input("\n  Start processing? (y/n): ").strip().lower()
    if confirm != 'y':
        print("  Aborted.")
        return

    # ── Process ─────────────────────────────────────────────────────────────
    all_results = []
    for file_path in input_files:
        result = process_file(
            file_path    = file_path,
            mode         = mode,
            template     = template,
            keywords     = keywords,
            all_categories = all_categories,
        )
        all_results.append(result)

    # ── Report ──────────────────────────────────────────────────────────────
    print_summary(all_results)
    generate_csv_report(all_results)
    return all_results


def run_pipeline(
    mode: str = "combined",
    template_name: str | None = None,
) -> list:
    
    from template_manager import load_template

    keywords       = load_keywords()
    all_categories = get_all_category_names()
    template       = load_template(template_name) if template_name else None

    setup_output_dirs()
    input_files = get_input_files()
    all_results = []

    for file_path in input_files:
        result = process_file(
            file_path      = file_path,
            mode           = mode,
            template       = template,
            keywords       = keywords,
            all_categories = all_categories,
        )
        all_results.append(result)

    print_summary(all_results)
    generate_csv_report(all_results)
    return all_results


if __name__ == "__main__":
    main()

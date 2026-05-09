import os
import json
from openai import OpenAI
from config import KEYWORDS_FILE, DATA_DIR, OPENAI_API_KEY # Ensure these are in config.py

# Initialize the OpenAI client here so it's available to all functions
client = OpenAI(api_key=OPENAI_API_KEY)

DEFAULT_KEYWORDS = {
    "Medical": ["patient", "diagnosis", "prescription", "clinic", "symptoms"],
    "Invoice": ["invoice", "total", "amount due", "tax", "billing"],
    "Tax": ["tax return", "irs", "deduction", "taxable income"],
    "Contract": ["agreement", "terms and conditions", "signature", "parties"],
}

def load_keywords() -> dict:
    if os.path.exists(KEYWORDS_FILE):
        with open(KEYWORDS_FILE) as f:
            return json.load(f)
    return DEFAULT_KEYWORDS.copy()

def save_keywords(keywords: dict):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(KEYWORDS_FILE, 'w') as f:
        json.dump(keywords, f, indent=2)
    print(f"  ✔  Keywords saved → {KEYWORDS_FILE}")

def expand_keywords_via_ai(category_name, current_keywords):
    print(f"\n  [AI] Generating keywords for: {category_name}...")
    prompt = (
        f"I have a document sorting machine. The category is '{category_name}'. "
        f"The current keywords are: {', '.join(current_keywords)}. "
        f"Please provide exactly 40 new, unique keywords or short phrases commonly found in these documents. "
        f"Return ONLY a comma-separated list of words."
    )
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}]
        )
        new_words_raw = response.choices[0].message.content.strip().split(",")
        return [word.strip().lower() for word in new_words_raw if word.strip()]
    except Exception as e:
        print(f"  [Error] OpenAI failed: {e}")
        return []

def edit_keywords_interactive():
    kw = load_keywords()
    print("\n" + "═"*46 + "\n  KEYWORD MANAGER (AI ENABLED)\n" + "═"*46)

    while True:
        cat_list = list(kw.items())
        print("\nCurrent Categories:")
        for i, (cat, words) in enumerate(cat_list, 1):
            print(f"  [{i:2d}] {cat:15s} ({len(words)} words)")

        print("\n  [a] Add category      [g] AI Generate Keywords")
        print("  [e] Edit manual       [d] Delete category")
        print("  [v] View all          [s] Save & Exit")
        
        cmd = input("\nChoice: ").strip().lower()

        if cmd == 'a':
            name = input("  New Category Name: ").strip()
            if name: kw[name] = []

        elif cmd == 'g':
            idx = input("  Generate for which category number? ").strip()
            if idx.isdigit() and (1 <= int(idx) <= len(cat_list)):
                cat = cat_list[int(idx)-1][0]
                new_words = expand_keywords_via_ai(cat, kw[cat])
                kw[cat] = list(set(kw[cat] + new_words)) # Merge & Deduplicate
                print(f"  ✔  Added {len(new_words)} words to {cat}.")

        elif cmd == 'e':
            idx = input("  Category number: ").strip()
            if idx.isdigit() and (1 <= int(idx) <= len(cat_list)):
                cat = cat_list[int(idx)-1][0]
                raw = input(f"  Add words to {cat} (comma-sep): ").strip()
                if raw:
                    new_list = [w.strip() for w in raw.split(',') if w.strip()]
                    kw[cat] = list(set(kw[cat] + new_list))

        elif cmd == 'd':
            idx = input("  Delete number: ").strip()
            if idx.isdigit() and (1 <= int(idx) <= len(cat_list)):
                del kw[cat_list[int(idx)-1][0]]

        elif cmd == 'v':
            idx = input("  View number: ").strip()
            if idx.isdigit() and (1 <= int(idx) <= len(cat_list)):
                cat = cat_list[int(idx)-1][0]
                print(f"\nKeywords for {cat}: {', '.join(kw[cat])}")

        elif cmd == 's':
            save_keywords(kw)
            break
        elif cmd == 'x': break

if __name__ == '__main__':
    edit_keywords_interactive()
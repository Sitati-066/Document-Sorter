"""
bin_router.py
─────────────────────────────────────────────
Maps document categories to physical bin numbers and output folder names.
Category-to-bin assignments are stored in data/categories.json.

EXTERNAL USE
────────────
This module is designed to be imported by other programs:

    from bin_router import get_bin_number, get_folder_name

    bin_num   = get_bin_number("Medical")    # → 1
    folder    = get_folder_name("Invoice")   # → "Invoice"

The main data structure returned per document in get_routing_info() is:
    {
        "category":  str,   # e.g. "Medical"
        "bin":       int,   # physical bin number 1–BIN_COUNT
        "folder":    str,   # output folder name
    }
"""
import os
import json
from config import CATEGORIES_FILE, DATA_DIR, BIN_COUNT

# ── Defaults ──────────────────────────────────────────────────────────────────
DEFAULT_CATEGORIES = {
    "Medical":       {"bin": 1, "folder": "Medical"},
    "Invoice":       {"bin": 2, "folder": "Invoice"},
    "Tax":           {"bin": 3, "folder": "Tax"},
    "Contract":      {"bin": 4, "folder": "Contract"},
    "Uncategorized": {"bin": 5, "folder": "Uncategorized"},
}


# ── Persistence ───────────────────────────────────────────────────────────────

def load_categories() -> dict:
    """Loads categories config, or returns defaults."""
    if os.path.exists(CATEGORIES_FILE):
        with open(CATEGORIES_FILE) as f:
            return json.load(f)
    return DEFAULT_CATEGORIES.copy()


def save_categories(categories: dict):
    """Saves categories config to categories.json."""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CATEGORIES_FILE, 'w') as f:
        json.dump(categories, f, indent=2)
    print(f"  ✔  Categories saved → {CATEGORIES_FILE}")


# ── Public API (importable) ───────────────────────────────────────────────────

def get_bin_number(category: str) -> int:
    """
    Returns the physical bin number for a category.
    Defaults to BIN_COUNT (last bin) if the category is not configured.

    Example:
        from bin_router import get_bin_number
        print(get_bin_number("Medical"))   # 1
    """
    cats = load_categories()
    return cats.get(category, {}).get("bin", BIN_COUNT)


def get_folder_name(category: str) -> str:
    """
    Returns the output folder name for a category.
    Defaults to "Uncategorized" if not configured.
    """
    cats = load_categories()
    return cats.get(category, {}).get("folder", "Uncategorized")


def get_routing_info(category: str) -> dict:
    """
    Returns a complete routing dict for a given category.

    Returns:
        { "category": str, "bin": int, "folder": str }

    Example:
        from bin_router import get_routing_info
        info = get_routing_info("Invoice")
        # { "category": "Invoice", "bin": 2, "folder": "Invoice" }
    """
    return {
        "category": category,
        "bin":      get_bin_number(category),
        "folder":   get_folder_name(category),
    }


def get_all_category_names() -> list:
    """Returns all configured category names."""
    return list(load_categories().keys())


# ── Interactive Setup ─────────────────────────────────────────────────────────

def setup_bins_interactive():
    """
    Interactive CLI to configure categories and their physical bin numbers.
    Run directly: python bin_router.py
    """
    cats = load_categories()
    print("\n══════════════════════════════════════════════")
    print("  BIN ROUTER SETUP")
    print(f"  Physical bins available: 1 – {BIN_COUNT}")
    print("  (Change BIN_COUNT in config.py to add more)")
    print("══════════════════════════════════════════════")

    while True:
        print("\nCurrent category → bin mapping:")
        cat_list = list(cats.items())
        for i, (cat, info) in enumerate(cat_list, 1):
            print(f"  [{i:2d}] {cat:20s}  →  Bin {info['bin']}  "
                  f"(folder: {info['folder']})")

        print("\n  [a] Add category")
        print("  [e] Edit bin / folder for a category")
        print("  [d] Delete category")
        print("  [s] Save & exit")
        print("  [x] Exit without saving")
        cmd = input("\nChoice: ").strip().lower()

        if cmd == 'a':
            name = input("  Category name (e.g. Medical): ").strip()
            if not name:
                continue
            folder = input(f"  Output folder name [{name}]: ").strip() or name
            bin_s  = input(f"  Physical bin number (1–{BIN_COUNT}): ").strip()
            bin_n  = int(bin_s) if bin_s.isdigit() and 1 <= int(bin_s) <= BIN_COUNT else BIN_COUNT
            cats[name] = {"bin": bin_n, "folder": folder}
            print(f"  ✔  Added '{name}' → Bin {bin_n}, folder '{folder}'")

        elif cmd == 'e':
            idx = input("  Category number: ").strip()
            if not idx.isdigit() or not (1 <= int(idx) <= len(cat_list)):
                print("  Invalid number."); continue
            cat   = cat_list[int(idx)-1][0]
            bin_s = input(f"  New bin for '{cat}' (1–{BIN_COUNT}): ").strip()
            if bin_s.isdigit():
                cats[cat]['bin'] = int(bin_s)
            fol = input(f"  New folder name [{cats[cat]['folder']}]: ").strip()
            if fol:
                cats[cat]['folder'] = fol
            print(f"  ✔  Updated '{cat}'.")

        elif cmd == 'd':
            idx = input("  Category number to delete: ").strip()
            if not idx.isdigit() or not (1 <= int(idx) <= len(cat_list)):
                print("  Invalid number."); continue
            cat = cat_list[int(idx)-1][0]
            confirm = input(f"  Delete '{cat}'? (y/n): ").strip().lower()
            if confirm == 'y':
                del cats[cat]
                print(f"  ✔  Deleted '{cat}'.")

        elif cmd == 's':
            save_categories(cats)
            break

        elif cmd == 'x':
            print("  Exiting without saving.")
            break


if __name__ == '__main__':
    setup_bins_interactive()

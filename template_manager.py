import os
import json
from config import TEMPLATE_DIR


def list_templates() -> list:
    if not os.path.exists(TEMPLATE_DIR):
        return []
    return [
        os.path.splitext(f)[0]
        for f in sorted(os.listdir(TEMPLATE_DIR))
        if f.endswith('.json')
    ]


def load_template(template_name: str) -> dict | None:
    """
    Loads a template by name.

    Args:
        template_name: Name without .json extension (e.g. "medical_form").

    Returns:
        Template dict or None if not found.
    """
    path = os.path.join(TEMPLATE_DIR, f"{template_name}.json")
    if not os.path.exists(path):
        print(f"  [Template] Not found: {path}")
        return None
    with open(path) as f:
        return json.load(f)


def select_template_interactive() -> dict | None:
    """
    Presents an interactive CLI menu for the user to choose a template.

    Returns the loaded template dict, or None if skipped.
    """
    templates = list_templates()
    if not templates:
        print("\n  No templates found in the templates/ directory.")
        print("  Run:  python template_builder.py <sample_image.jpg>")
        return None

    print("\nAvailable templates:")
    for i, name in enumerate(templates, 1):
        t = load_template(name)
        fields_summary = ", ".join(t.get("fields", {}).keys()) if t else "?"
        print(f"  [{i}] {name}  —  fields: {fields_summary}")
    print("  [0] Skip template sorting")

    choice = input("\nSelect template number: ").strip()
    if not choice.isdigit():
        return None
    idx = int(choice)
    if idx == 0:
        return None
    if 1 <= idx <= len(templates):
        return load_template(templates[idx - 1])
    print("  Invalid choice — skipping template.")
    return None


def get_sort_fields(template: dict) -> dict:
    """
    Returns only the fields flagged as sort-relevant.

    A field is included if either:
      - "use_for_sort"  is True  (use extracted value to make sort decisions)
      - "use_as_folder" is True  (use extracted value as the output sub-folder)

    Returns:
        { field_name: field_config_dict }
    """
    return {
        name: cfg
        for name, cfg in template.get("fields", {}).items()
        if cfg.get("use_for_sort") or cfg.get("use_as_folder")
    }


def get_folder_field(template: dict) -> str | None:
    """
    Returns the name of the first field marked as use_as_folder, or None.
    This field's extracted value will become the output sub-folder name.
    """
    for name, cfg in template.get("fields", {}).items():
        if cfg.get("use_as_folder"):
            return name
    return None

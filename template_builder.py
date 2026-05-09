import cv2
import os
import json
import argparse
import tkinter as tk
from tkinter import simpledialog, ttk, messagebox
from config import TEMPLATE_DIR

FIELD_TYPES = ["text", "date", "amount", "number", "name", "checkbox"]
TYPE_COLORS = {
    "text":     (0,  200,   0),
    "date":     (0,  165, 255),
    "amount":   (0,  255, 255),
    "number":   (255, 165,  0),
    "name":     (255,   0, 255),
    "checkbox": (0,    0, 255),
}

_drawing     = False
_ix, _iy     = -1, -1
_img         = None   # live canvas (has drawings on it)
_clone       = None   # clean backup of original
_fields: dict = {}    # { field_name: { type, coords, use_for_sort, use_as_folder } }
_WIN         = "Template Builder  |  s=save  c=clear  u=undo  q=quit"


# ── Tkinter dialogs ───────────────────────────────────────────────────────────

def _ask_field_details(x: int, y: int, w: int, h: int) -> dict | None:
    """Pops up a dialog to collect field name, type, and options."""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)

    dialog = tk.Toplevel(root)
    dialog.title("Define Field")
    dialog.resizable(False, False)
    dialog.attributes('-topmost', True)
    dialog.grab_set()

    result = {}

    # Region label
    tk.Label(dialog, text=f"Region  x={x}  y={y}  {w}×{h}px",
             font=('Courier', 9, 'italic'), fg='#666').grid(
        row=0, columnspan=2, padx=14, pady=(10, 6), sticky='w')

    # Field name
    tk.Label(dialog, text="Field name:", anchor='e').grid(
        row=1, column=0, padx=(14, 4), pady=5, sticky='e')
    name_var = tk.StringVar()
    name_ent = tk.Entry(dialog, textvariable=name_var, width=24, font=('Arial', 10))
    name_ent.grid(row=1, column=1, padx=(0, 14), pady=5)
    name_ent.focus()

    # Field type
    tk.Label(dialog, text="Field type:", anchor='e').grid(
        row=2, column=0, padx=(14, 4), pady=5, sticky='e')
    type_var = tk.StringVar(value="text")
    type_cb  = ttk.Combobox(dialog, textvariable=type_var,
                             values=FIELD_TYPES, state='readonly', width=22)
    type_cb.grid(row=2, column=1, padx=(0, 14), pady=5)

    # Options
    sort_var   = tk.BooleanVar(value=False)
    folder_var = tk.BooleanVar(value=False)
    tk.Checkbutton(dialog, text="Use extracted value for sorting",
                   variable=sort_var).grid(
        row=3, columnspan=2, padx=14, pady=2, sticky='w')
    tk.Checkbutton(dialog, text="Use extracted value as sub-folder name",
                   variable=folder_var).grid(
        row=4, columnspan=2, padx=14, pady=2, sticky='w')

    # Buttons
    def _ok(_evt=None):
        n = name_var.get().strip().replace(" ", "_")
        if not n:
            name_ent.config(bg='#ffcccc')
            return
        result.update({
            "name":          n,
            "type":          type_var.get(),
            "use_for_sort":  sort_var.get(),
            "use_as_folder": folder_var.get(),
        })
        dialog.destroy()
        root.destroy()

    def _cancel(_evt=None):
        root.destroy()

    btn_row = tk.Frame(dialog)
    btn_row.grid(row=5, columnspan=2, pady=12)
    tk.Button(btn_row, text="OK",     width=10, command=_ok).pack(side='left',  padx=6)
    tk.Button(btn_row, text="Cancel", width=10, command=_cancel).pack(side='left', padx=6)
    dialog.bind('<Return>', _ok)
    dialog.bind('<Escape>', _cancel)
    root.wait_window(dialog)

    return result if result else None


def _ask_template_name() -> str | None:
    """Asks the user for a template name via a simple dialog."""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    name = simpledialog.askstring(
        "Save Template",
        "Enter a name for this template\n(e.g.  medical_form  or  invoice_2024):",
        parent=root,
    )
    root.destroy()
    return name.strip().replace(" ", "_") if name and name.strip() else None


# ── Drawing callbacks ─────────────────────────────────────────────────────────

def _redraw_all():
    """Redraws all saved fields onto the canvas."""
    global _img
    _img = _clone.copy()
    for fname, fdata in _fields.items():
        fx, fy, fw, fh = fdata['coords']
        color = TYPE_COLORS.get(fdata['type'], (0, 200, 0))
        cv2.rectangle(_img, (fx, fy), (fx + fw, fy + fh), color, 2)
        label = f"{fname}  [{fdata['type']}]"
        cv2.putText(_img, label, (fx, max(fy - 6, 14)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, color, 1, cv2.LINE_AA)
    cv2.imshow(_WIN, _img)


def _mouse_cb(event, x, y, _flags, _param):
    global _drawing, _ix, _iy, _img

    if event == cv2.EVENT_LBUTTONDOWN:
        _drawing = True
        _ix, _iy = x, y

    elif event == cv2.EVENT_MOUSEMOVE and _drawing:
        tmp = _img.copy()
        cv2.rectangle(tmp, (_ix, _iy), (x, y), (255, 255, 0), 2)
        cv2.imshow(_WIN, tmp)

    elif event == cv2.EVENT_LBUTTONUP:
        _drawing = False
        x0, x1  = min(_ix, x), max(_ix, x)
        y0, y1  = min(_iy, y), max(_iy, y)
        rw, rh  = x1 - x0, y1 - y0

        if rw < 5 or rh < 5:
            return

        details = _ask_field_details(x0, y0, rw, rh)
        if not details:
            return

        # Warn if name already used
        if details['name'] in _fields:
            root = tk.Tk(); root.withdraw()
            if not messagebox.askyesno(
                "Duplicate name",
                f"Field '{details['name']}' already exists. Overwrite?",
                parent=root
            ):
                root.destroy()
                return
            root.destroy()

        _fields[details['name']] = {
            "type":          details['type'],
            "coords":        [x0, y0, rw, rh],
            "use_for_sort":  details['use_for_sort'],
            "use_as_folder": details['use_as_folder'],
        }
        print(f"  ✔  Field '{details['name']}' ({details['type']})  "
              f"[{x0}, {y0}, {rw}, {rh}]")
        _redraw_all()


# ── Save ──────────────────────────────────────────────────────────────────────

def _save_template():
    if not _fields:
        print("  ✗  No fields defined — draw some zones first.")
        return

    name = _ask_template_name()
    if not name:
        return

    os.makedirs(TEMPLATE_DIR, exist_ok=True)
    path = os.path.join(TEMPLATE_DIR, f"{name}.json")
    data = {
        "name":        name,
        "description": f"Template: {name}",
        "fields":      _fields,
    }
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"\n  ✔  Template saved → {path}")
    print(f"     Fields: {list(_fields.keys())}\n")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Template Builder — draw zones on a document to define a sorting template.")
    parser.add_argument("image_path", help="Path to a sample scanned document (.jpg or .png).")
    args = parser.parse_args()

    if not os.path.exists(args.image_path):
        print(f"  ✗  File not found: {args.image_path}")
        return

    global _img, _clone
    _img = cv2.imread(args.image_path)
    if _img is None:
        print("  ✗  OpenCV could not read the image.")
        return

    h, w = _img.shape[:2]
    if h > 1000:
        print(f"\n  ⚠  Image is {h}px tall — consider downscaling your sample "
              f"image first,\n     or the zone coordinates here may not match "
              f"your production scans.")

    _clone = _img.copy()
    cv2.namedWindow(_WIN, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(_WIN, _mouse_cb)

    print("\n══════════════════════════════════════════════")
    print("  TEMPLATE BUILDER")
    print("══════════════════════════════════════════════")
    print("  Drag over any region on the document image.")
    print("  A dialog will ask you to name and type it.")
    print()
    print("  Colour guide:")
    for ftype, color in TYPE_COLORS.items():
        b, g, r = color
        print(f"    {ftype:10s} → BGR({b},{g},{r})")
    print()
    print("  s  = Save template to templates/")
    print("  c  = Clear all zones")
    print("  u  = Undo last zone")
    print("  q / ESC = Quit without saving")
    print("══════════════════════════════════════════════\n")

    while True:
        cv2.imshow(_WIN, _img)
        key = cv2.waitKey(20) & 0xFF

        if key == ord('s'):
            _save_template()
        elif key == ord('c'):
            _fields.clear()
            _redraw_all()
            print("  Cleared all zones.")
        elif key == ord('u'):
            if _fields:
                removed = list(_fields.keys())[-1]
                del _fields[removed]
                _redraw_all()
                print(f"  Removed zone: {removed}")
            else:
                print("  Nothing to undo.")
        elif key in (ord('q'), 27):
            break

    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()

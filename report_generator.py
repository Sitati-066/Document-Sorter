
import os
import csv
from datetime import datetime
from collections import Counter
from config import OUTPUT_DIR


def generate_csv_report(results: list) -> str:
    reports_dir = os.path.join(OUTPUT_DIR, "reports")
    os.makedirs(reports_dir, exist_ok=True)

    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(reports_dir, f"sort_report_{ts}.csv")

    fieldnames = [
        "filename", "original_path", "category", "bin",
        "sort_mode_used", "confidence", "zone_data",
        "dest_path", "timestamp",
    ]

    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        for r in results:
            row = dict(r)
            if isinstance(row.get('zone_data'), dict):
                row['zone_data'] = "; ".join(
                    f"{k}={v}" for k, v in row['zone_data'].items()
                )
            writer.writerow(row)

    print(f"\n  ✔  Report saved → {path}")
    return path


def print_summary(results: list):
    if not results:
        print("  No documents were processed.")
        return

    bin_counts = Counter(r['bin'] for r in results)
    cat_counts = Counter(r['category'] for r in results)
    mode_counts = Counter(r.get('sort_mode_used', 'unknown') for r in results)

    print("\n" + "═" * 55)
    print("  PROCESSING SUMMARY")
    print("═" * 55)
    print(f"  Total documents processed : {len(results)}")
    print()
    print("  By category:")
    for cat, count in sorted(cat_counts.items()):
        bar = "█" * count
        print(f"    {cat:20s}  {count:4d}  {bar}")
    print()
    print("  By physical bin:")
    for bin_n in sorted(bin_counts):
        bar = "█" * bin_counts[bin_n]
        print(f"    Bin {bin_n}  {bin_counts[bin_n]:4d} docs  {bar}")
    print()
    print("  Sort mode used:")
    for mode, count in sorted(mode_counts.items()):
        print(f"    {mode:12s}  {count:4d}")
    print("═" * 55)



def get_results_for_external_use(results: list) -> list:
    return [
        {
            "filename":       r.get("filename", ""),
            "category":       r.get("category", "Uncategorized"),
            "bin":            int(r.get("bin", 5)),
            "sort_mode_used": r.get("sort_mode_used", ""),
            "confidence":     r.get("confidence", "n/a"),
            "zone_data":      r.get("zone_data", {}),
            "dest_path":      r.get("dest_path", ""),
            "timestamp":      r.get("timestamp", ""),
        }
        for r in results
    ]

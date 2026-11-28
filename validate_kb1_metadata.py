
import json
from pathlib import Path
from collections import Counter

file_path = Path("data/processed/kb1_all_tables.json")

with file_path.open("r", encoding="utf-8") as f:
    records = json.load(f)

expected = {
    ("LFPR", "Usual Status"),
    ("WPR", "Usual Status"),
    ("UR", "Usual Status"),
    ("LFPR", "CWS"),
    ("WPR", "CWS"),
    ("UR", "CWS")
}

actual = {
    (r["indicator"], r["status"])
    for r in records
}

print("========== METADATA VALIDATION ==========")

print("\nExpected tables:", len(expected))
print("Found tables:", len(actual))

if expected != actual:
    print("ERROR: Table combinations do not match.")
    print("Missing:", expected - actual)
    print("Unexpected:", actual - expected)
    raise SystemExit

for table in sorted(expected):
    subset = [
        r for r in records
        if (r["indicator"], r["status"]) == table
    ]

    years = {r["year"] for r in subset}
    geographies = {r["geography"] for r in subset}
    genders = {r["gender"] for r in subset}

    print(f"\n{table}")
    print("Records:", len(subset))
    print("Years:", len(years))
    print("Geographies:", sorted(geographies))
    print("Genders:", sorted(genders))

    assert len(subset) == 63
    assert len(years) == 7
    assert len(geographies) == 3
    assert len(genders) == 3

print("\nMETADATA VALIDATION PASSED")

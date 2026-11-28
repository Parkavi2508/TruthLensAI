
import json
import re
from pathlib import Path

OCR_FOLDER = Path("data/processed/kb1_ocr_300dpi")
OUTPUT_FILE = Path("data/processed/kb1_all_tables.json")

# Page number, indicator, status
TABLES = {
    5: ("LFPR", "Usual Status"),
    7: ("WPR", "Usual Status"),
    9: ("UR", "Usual Status"),
    11: ("LFPR", "CWS"),
    13: ("WPR", "CWS"),
    15: ("UR", "CWS"),
}

COLUMNS = [
    ("Rural", "Male"),
    ("Rural", "Female"),
    ("Rural", "Person"),
    ("Urban", "Male"),
    ("Urban", "Female"),
    ("Urban", "Person"),
    ("Rural+Urban", "Male"),
    ("Rural+Urban", "Female"),
    ("Rural+Urban", "Person"),
]

YEAR_PATTERN = r"(?m)^\s*(20\d{2}-\d{2})\s*"

all_records = []

for page_number, (indicator, status) in TABLES.items():

    file_path = OCR_FOLDER / f"page_{page_number}.txt"
    text = file_path.read_text(encoding="utf-8")

    # Restrict extraction to the table, before explanatory notes.
    table_text = text.split("Note:")[0]

    years = list(re.finditer(YEAR_PATTERN, table_text))

    print(f"\nProcessing page {page_number}: {indicator} - {status}")

    for index, match in enumerate(years):

        year = match.group(1)

        start = match.end()
        end = (
            years[index + 1].start()
            if index + 1 < len(years)
            else len(table_text)
        )

        section = table_text[start:end]

        values = re.findall(
            r"(?<![\w.])\d{1,2}\.\d(?!\d)",
            section
        )

        if len(values) != 9:
            print(f"ERROR: {year} has {len(values)} values")
            continue

        for (geography, gender), value in zip(COLUMNS, values):

            all_records.append({
                "source_file": "kb1.pdf",
                "page": page_number,
                "indicator": indicator,
                "status": status,
                "year": year,
                "geography": geography,
                "gender": gender,
                "value": float(value)
            })

        print(f"SUCCESS: {year} - 9 values")

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE.write_text(
    json.dumps(all_records, indent=4),
    encoding="utf-8"
)

print("\n========== EXTRACTION SUMMARY ==========")
print("Tables processed:", len(TABLES))
print("Total records:", len(all_records))
print("Expected records:", 6 * 7 * 9)
print("Saved:", OUTPUT_FILE)

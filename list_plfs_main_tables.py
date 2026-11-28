import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

FILE = PROJECT_ROOT / "data" / "processed" / "extracted_tables.json"

with FILE.open("r", encoding="utf-8") as f:
    tables = json.load(f)

for source in ["kb2.pdf", "kb3.pdf"]:

    print("\n" + "=" * 75)
    print(f"MAIN PLFS TABLES — {source}")
    print("=" * 75)

    count = 0

    for table in tables:

        if table.get("source_file") != source:
            continue

        rows = table.get("rows", [])

        if not rows:
            continue

        # The first row generally contains the table title.
        title = " ".join(
            str(cell).strip()
            for cell in rows[0]
            if cell and str(cell).strip()
        )

        if "टेबल" not in title and "Table" not in title:
            continue

        count += 1

        print(f"\nPage: {table.get('page_number')}")
        print(f"Table number: {table.get('table_number')}")
        print(f"Rows: {len(rows)}")
        print("Title:", title[:400])

    print(f"\nTotal titled tables found: {count}")
    

import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "extracted_tables.json"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "kb2_kb3_unified.json"
REVIEW_FILE = PROJECT_ROOT / "data" / "processed" / "kb2_kb3_review.json"

# Table pages in both annual reports
PAGE_CONFIG = {
    11: ("LFPR", "Usual Status"),
    12: ("WPR", "Usual Status"),
    13: ("UR", "Usual Status"),
    14: ("LFPR", "CWS"),
    15: ("WPR", "CWS"),
    16: ("UR", "CWS"),
}

GEOGRAPHIES = ["Rural", "Urban", "Rural+Urban"]
GENDERS = ["Male", "Female", "Person"]

YEAR_PATTERN = re.compile(r"20\d{2}-\d{2}")
NUMBER_PATTERN = re.compile(r"(?<![\w.])\d{1,2}\.\d(?!\d)")


def is_age_15_plus(text):
    text = str(text).lower()
    return (
        "15" in text
        and ("वष" in text or "age" in text)
        and ("अधक" in text or "above" in text or "और उससे" in text)
    )


def extract_year(row):
    for cell in row:
        match = YEAR_PATTERN.search(str(cell))
        if match:
            return match.group(0)
    return None


def extract_numbers(row):
    values = []

    # Skip the first cell, which contains the age-group description.
    for cell in row[1:]:
        matches = NUMBER_PATTERN.findall(str(cell))
        for match in matches:
            values.append(float(match))

    return values


def main():
    with INPUT_FILE.open("r", encoding="utf-8") as f:
        tables = json.load(f)

    records = []
    review_items = []

    for table in tables:
        source = table.get("source_file")
        page = table.get("page_number")

        if source not in ("kb2.pdf", "kb3.pdf"):
            continue

        if page not in PAGE_CONFIG:
            continue

        indicator, status = PAGE_CONFIG[page]
        current_year = None

        for row_index, row in enumerate(table.get("rows", [])):
            year = extract_year(row)

            # A year heading updates the current survey year.
            if year:
                current_year = year

            if not row:
                continue

            age_text = str(row[0])

            if not is_age_15_plus(age_text):
                continue

            if not current_year:
                review_items.append({
                    "source_file": source,
                    "page_number": page,
                    "row_index": row_index,
                    "reason": "Age 15+ row found without a survey year",
                    "row": row,
                })
                continue

            values = extract_numbers(row)

            if len(values) != 9:
                review_items.append({
                    "source_file": source,
                    "page_number": page,
                    "row_index": row_index,
                    "year": current_year,
                    "indicator": indicator,
                    "status": status,
                    "reason": f"Expected 9 values, found {len(values)}",
                    "row": row,
                    "extracted_values": values,
                })
                continue

            for geo_index, geography in enumerate(GEOGRAPHIES):
                for gender_index, gender in enumerate(GENDERS):
                    value_index = geo_index * 3 + gender_index

                    records.append({
                        "source_file": source,
                        "page_number": page,
                        "indicator": indicator,
                        "status": status,
                        "year": current_year,
                        "age_group": "15 years and above",
                        "geography": geography,
                        "gender": gender,
                        "value": values[value_index],
                    })

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    with REVIEW_FILE.open("w", encoding="utf-8") as f:
        json.dump(review_items, f, ensure_ascii=False, indent=2)

    print("\n========== UNIFIED EXTRACTION SUMMARY ==========")
    print("Records extracted:", len(records))
    print("Rows requiring review:", len(review_items))
    print("Sources:", sorted(set(r["source_file"] for r in records)))
    print("Indicators:", sorted(set(r["indicator"] for r in records)))
    print("Statuses:", sorted(set(r["status"] for r in records)))
    print("Survey years:", sorted(set(r["year"] for r in records)))
    print("\nSaved:", OUTPUT_FILE)
    print("Review file:", REVIEW_FILE)

    print("\n========== RECORD COUNTS ==========")
    counts = {}

    for record in records:
        key = (
            record["source_file"],
            record["indicator"],
            record["status"],
            record["year"],
        )
        counts[key] = counts.get(key, 0) + 1

    for key, count in sorted(counts.items()):
        print(key, ":", count)

    print("\n========== REVIEW ITEMS ==========")
    for item in review_items:
        print(
            item["source_file"],
            "Page:", item["page_number"],
            "Row:", item["row_index"],
            "|", item["reason"],
        )


if __name__ == "__main__":
    main()


import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"

INPUT_FILES = [
    DATA / "kb1_all_tables.json",
    DATA / "kb2_kb3_unified.json",
]

OUTPUT_FILE = DATA / "unified_statistical_evidence.json"


def load_records(path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def normalize_record(record):
    source = record["source_file"]
    status = record["status"]

    # KB1 uses "page"; KB2 and KB3 use "page_number".
    page = record.get("page_number", record.get("page"))

    reference_period = (
        "Last 365 days"
        if status == "Usual Status"
        else "Last 7 days"
    )

    return {
        "source_file": source,
        "page_number": page,
        "indicator": record["indicator"],
        "year": record["year"],
        "status": status,
        "reference_period": reference_period,
        "age_group": record.get(
            "age_group", "15 years and above"
        ),
        "geography": record["geography"],
        "gender": record["gender"],
        "value": float(record["value"]),
        "unit": "percent",
        "source_type": "official PLFS report",
    }


def main():
    all_records = []

    for path in INPUT_FILES:
        records = load_records(path)
        all_records.extend(records)
        print(f"Loaded {path.name}: {len(records)} records")

    unified = [
        normalize_record(record)
        for record in all_records
    ]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(unified, f, ensure_ascii=False, indent=2)

    print("\n========== UNIFIED EVIDENCE DATASET ==========")
    print("Total records:", len(unified))
    print(
        "Sources:",
        sorted({r["source_file"] for r in unified})
    )
    print(
        "Indicators:",
        sorted({r["indicator"] for r in unified})
    )
    print(
        "Statuses:",
        sorted({r["status"] for r in unified})
    )
    print(
        "Survey years:",
        sorted({r["year"] for r in unified})
    )
    print(
        "Age groups:",
        sorted({r["age_group"] for r in unified})
    )
    print("\nSaved:", OUTPUT_FILE)

    print("\n========== SAMPLE RECORD ==========")
    print(json.dumps(unified[0], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()


import json
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"

FILES = {
    "kb1": DATA / "kb1_all_tables.json",
    "kb2_kb3": DATA / "kb2_kb3_unified.json",
}

EXPECTED_INDICATORS = ["LFPR", "WPR", "UR"]
EXPECTED_STATUSES = ["Usual Status", "CWS"]
EXPECTED_GEOGRAPHIES = ["Rural", "Urban", "Rural+Urban"]
EXPECTED_GENDERS = ["Male", "Female", "Person"]


def load_json(path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def make_key(record):
    return (
        record["indicator"],
        record["status"],
        record["year"],
        record["geography"],
        record["gender"],
    )


def main():
    kb1 = load_json(FILES["kb1"])
    combined = load_json(FILES["kb2_kb3"])

    kb2 = [r for r in combined if r["source_file"] == "kb2.pdf"]
    kb3 = [r for r in combined if r["source_file"] == "kb3.pdf"]

    all_records = kb1 + combined

    print("\n========== DATASET COUNTS ==========")
    print("KB1:", len(kb1))
    print("KB2:", len(kb2))
    print("KB3:", len(kb3))
    print("Total:", len(all_records))

    errors = []

    # 1. Check required fields and values.
    required = [
        "source_file", "indicator", "status", "year",
        "geography", "gender", "value"
    ]

    for index, record in enumerate(all_records):
        for field in required:
            if field not in record:
                errors.append(f"Record {index}: missing {field}")

        try:
            value = float(record["value"])
            if not 0 <= value <= 100:
                errors.append(
                    f"Record {index}: value outside 0-100: {value}"
                )
        except (ValueError, TypeError, KeyError):
            errors.append(f"Record {index}: invalid numerical value")

    # 2. Check duplicate keys within each source.
    duplicates = []

    for source in ["kb1.pdf", "kb2.pdf", "kb3.pdf"]:
        source_records = [
            r for r in all_records if r["source_file"] == source
        ]
        counts = Counter(make_key(r) for r in source_records)

        for key, count in counts.items():
            if count > 1:
                duplicates.append((source, key, count))

    # 3. Check expected combinations for every source/year.
    groups = defaultdict(set)

    for record in all_records:
        group_key = (
            record["source_file"],
            record["indicator"],
            record["status"],
            record["year"],
        )
        groups[group_key].add(
            (record["geography"], record["gender"])
        )

    expected = {
        (geo, gender)
        for geo in EXPECTED_GEOGRAPHIES
        for gender in EXPECTED_GENDERS
    }

    incomplete = []

    for group_key, combinations in sorted(groups.items()):
        missing = expected - combinations
        extra = combinations - expected

        if missing or extra:
            incomplete.append((group_key, missing, extra))

    # 4. Compare overlapping values between reports.
    by_source = defaultdict(dict)

    for record in all_records:
        by_source[record["source_file"]][make_key(record)] = record["value"]

    comparisons = [
        ("kb1.pdf", "kb2.pdf"),
        ("kb1.pdf", "kb3.pdf"),
        ("kb2.pdf", "kb3.pdf"),
    ]

    print("\n========== CROSS-REPORT COMPARISON ==========")

    for source_a, source_b in comparisons:
        data_a = by_source[source_a]
        data_b = by_source[source_b]

        common_keys = set(data_a) & set(data_b)
        matches = 0
        differences = []

        for key in sorted(common_keys):
            value_a = float(data_a[key])
            value_b = float(data_b[key])

            if abs(value_a - value_b) < 0.0001:
                matches += 1
            else:
                differences.append((key, value_a, value_b))

        print(f"\n{source_a} vs {source_b}")
        print("Common records:", len(common_keys))
        print("Matching values:", matches)
        print("Different values:", len(differences))

        for key, value_a, value_b in differences[:10]:
            print("DIFFERENCE:", key, "|", value_a, "vs", value_b)

    # 5. Final validation summary.
    print("\n========== VALIDATION SUMMARY ==========")
    print("Invalid/missing fields or values:", len(errors))
    print("Duplicate records:", len(duplicates))
    print("Incomplete source/table/year groups:", len(incomplete))

    if errors:
        print("\nFirst errors:")
        for item in errors[:10]:
            print(item)

    if duplicates:
        print("\nFirst duplicates:")
        for item in duplicates[:10]:
            print(item)

    if incomplete:
        print("\nFirst incomplete groups:")
        for item in incomplete[:10]:
            print(item)

    if not errors and not duplicates and not incomplete:
        print("\nSTRUCTURAL VALIDATION PASSED")
    else:
        print("\nSTRUCTURAL VALIDATION NEEDS REVIEW")


if __name__ == "__main__":
    main()

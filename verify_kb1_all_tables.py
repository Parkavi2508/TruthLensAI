
import json
from pathlib import Path
from collections import Counter

file_path = Path("data/processed/kb1_all_tables.json")

with file_path.open("r", encoding="utf-8") as file:
    records = json.load(file)

expected_pages = {5, 7, 9, 11, 13, 15}
expected_years = {
    "2023-24", "2022-23", "2021-22",
    "2020-21", "2019-20", "2018-19", "2017-18"
}

expected_geographies = {"Rural", "Urban", "Rural+Urban"}
expected_genders = {"Male", "Female", "Person"}

print("========== STRUCTURAL VALIDATION ==========")

print("Total records:", len(records))

# Check total records
assert len(records) == 378, "Incorrect record count"

# Check pages
actual_pages = {r["page"] for r in records}
assert actual_pages == expected_pages, "Missing or unexpected pages"

# Check required fields
required_fields = {
    "source_file", "page", "indicator", "status",
    "year", "geography", "gender", "value"
}

for record in records:
    assert required_fields.issubset(record.keys())
    assert record["year"] in expected_years
    assert record["geography"] in expected_geographies
    assert record["gender"] in expected_genders
    assert isinstance(record["value"], (int, float))
    assert 0 <= record["value"] <= 100

# Check each table has 63 records
table_counts = Counter(
    (r["indicator"], r["status"]) for r in records
)

for table, count in sorted(table_counts.items()):
    print(f"{table}: {count} records")
    assert count == 63, f"Incorrect record count for {table}"

# Check duplicate combinations
keys = [
    (
        r["page"], r["year"], r["geography"], r["gender"]
    )
    for r in records
]

assert len(keys) == len(set(keys)), "Duplicate records found"

print("\nMissing records: 0")
print("Invalid values: 0")
print("Duplicate records: 0")
print("VALIDATION PASSED")

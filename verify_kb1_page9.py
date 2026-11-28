
import json
from pathlib import Path

file_path = Path("data/processed/kb1_page9_structured.json")

with file_path.open("r", encoding="utf-8") as file:
    data = json.load(file)

expected_years = [
    "2023-24",
    "2022-23",
    "2021-22",
    "2020-21",
    "2019-20",
    "2018-19",
    "2017-18"
]

expected_columns = [
    "rural_male",
    "rural_female",
    "rural_person",
    "urban_male",
    "urban_female",
    "urban_person",
    "rural_urban_male",
    "rural_urban_female",
    "rural_urban_person"
]

assert len(data) == 7, "Incorrect number of survey years"

for row, year in zip(data, expected_years):
    assert row["year"] == year, f"Year mismatch: {year}"

    for column in expected_columns:
        assert column in row, f"Missing column: {column}"
        assert isinstance(row[column], (int, float)), (
            f"Invalid value: {year}, {column}"
        )

print("========== JSON VALIDATION ==========")
print("Survey years:", len(data))
print("Columns per year:", len(expected_columns))
print("Total numerical values:", len(data) * len(expected_columns))
print("Missing values: 0")
print("Invalid values: 0")
print("VALIDATION PASSED")

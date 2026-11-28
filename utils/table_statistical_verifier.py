
import json
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

TABLES_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "extracted_tables.json"
)


def normalize_year(year):
    """Normalize formats such as 2022-23 and 2022–23."""

    if not year:
        return None

    match = re.fullmatch(
        r"\s*(20\d{2})\s*[-–—/]\s*(?:20)?(\d{2})\s*",
        str(year)
    )

    if not match:
        return None

    return f"{match.group(1)}-{match.group(2)}"


def clean_percentage(value):
    """Accept only clean numerical percentage values."""

    if value is None:
        return None

    value = str(value).strip()

    if not re.fullmatch(r"\d{1,3}(?:\.\d{1,2})?", value):
        return None

    number = float(value)

    if not 0 <= number <= 100:
        return None

    return number


def extract_ur_from_tables(
    requested_year,
    requested_population="Persons",
    source_file=None
):
    """
    Extract the All India unemployment rate for people
    aged 15 years and above from extracted PDF tables.

    This initial implementation targets the identified
    PLFS Unemployment Rate table structure.
    """

    year = normalize_year(requested_year)

    if not year:
        return None

    population = str(requested_population).strip().lower()

    column_mapping = {
        "male": (7, "Rural+Urban Male"),
        "female": (9, "Rural+Urban Female"),
        "persons": (11, "Rural+Urban Persons")
    }

    if population not in column_mapping:
        return None

    column_index, column_name = column_mapping[population]

    if not TABLES_FILE.exists():
        print("Extracted tables JSON file not found.")
        return None

    with TABLES_FILE.open("r", encoding="utf-8") as file:
        tables = json.load(file)

    for table in tables:

    # Optionally restrict extraction to a specific PDF.
        if source_file and table.get("source_file") != source_file:
            continue

        rows = table.get("rows", [])

        if not rows:
            continue

        # Identify the unemployment-rate table.
        title = " ".join(str(cell) for cell in rows[0])

        if "टेबल 3" not in title or "दर" not in title:
            continue

        current_year = None

        for row in rows:

            row_text = " ".join(str(cell) for cell in row)

            # Detect a PLFS year heading.
            year_match = re.search(
                r"(20\d{2}\s*[-–—/]\s*(?:20)?\d{2})",
                row_text
            )

            if year_match:
                current_year = normalize_year(year_match.group(1))
                continue

            if current_year != year:
                continue

            if len(row) <= column_index:
                continue

            # Find the age 15 years and above row.
            age_label = str(row[0]).lower()

            if not re.search(r"\b15\b", age_label):
                continue

            official_value = clean_percentage(row[column_index])

            if official_value is None:
                continue

            return {
                "year": year,
                "indicator": "UR",
                "geography": "All India (Rural + Urban)",
                "population": (
                    f"{population.title()} aged 15 years and above"
                ),
                "age_group": "15 years and above",
                "status": "Usual Status (ps+ss)",
                "value": official_value,
                "unit": "percent",
                "column": column_name,
                "source_file": table.get("source_file"),
                "page_number": table.get("page_number"),
                "table_number": table.get("table_number")
            }

    return None


if __name__ == "__main__":

    print("========== REAL PDF TABLE EXTRACTION ==========")

    for population in ["Male", "Female", "Persons"]:

        result = extract_ur_from_tables(
            requested_year="2022-23",
            requested_population=population
        )

        print(f"\nPopulation: {population}")
        print("Result:", result)


import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent

DATASET_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "unified_statistical_evidence.json"
)


def load_unified_dataset():
    """Load the validated structured PLFS evidence records."""

    if not DATASET_FILE.exists():
        raise FileNotFoundError(
            f"Unified dataset not found: {DATASET_FILE}"
        )

    with open(DATASET_FILE, "r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError("Dataset must contain a list of records.")

    return records


def normalize_year(year):
    """Normalize survey-year notation."""

    if year is None:
        return None

    value = str(year).strip().replace("/", "-").replace("–", "-").replace("—", "-")

    if len(value) == 7 and value[:4].isdigit() and value[5:].isdigit():
        return value

    return None


def normalize_indicator(indicator):
    """Accept only the three supported PLFS indicators."""

    if not indicator:
        return None

    value = str(indicator).strip().upper()

    aliases = {
        "UNEMPLOYMENT RATE": "UR",
        "LABOUR FORCE PARTICIPATION RATE": "LFPR",
        "LABOR FORCE PARTICIPATION RATE": "LFPR",
        "WORKER POPULATION RATIO": "WPR",
    }

    value = aliases.get(value, value)

    return value if value in {"UR", "LFPR", "WPR"} else None


def normalize_status(status):
    """Normalize PLFS statistical status."""

    if not status:
        return None

    value = str(status).strip().lower()

    if "usual" in value:
        return "Usual Status"

    if "cws" in value or "current weekly" in value:
        return "CWS"

    return None


def normalize_geography(geography):
    """Map All India to the Rural+Urban combined category."""

    if not geography:
        return None

    value = str(geography).strip().lower()

    if value in {
        "all india",
        "india",
        "pan india",
        "rural+urban",
        "rural + urban",
        "all india (rural + urban)",
    }:
        return "Rural+Urban"

    if value in {"rural", "urban"}:
        return value.title()

    return None


def normalize_gender(population):
    """Normalize Male, Female and Persons categories."""

    if not population:
        return None

    value = str(population).strip().lower()

    if value in {"male", "men"}:
        return "Male"

    if value in {"female", "women"}:
        return "Female"

    if value in {"person", "persons", "people", "all persons"}:
        return "Persons"

    return None
def normalize_age_group(value):
    """Normalize PLFS age-group labels. Defaults to MoSPI headline standard '15 years and above' if omitted."""

    if not value:
        return "15 years and above"

    text = str(value).strip().lower()
    text = text.replace("+", " and above")
    text = " ".join(text.split())

    if "15" in text and (
        "above" in text or "older" in text
    ):
        return "15 years and above"

    return text


def find_matching_records(
    records,
    year,
    indicator,
    status="Usual Status",
    geography="All India",
    population="Persons",
    age_group="15 years and above",
):
    """Find records matching all requested statistical dimensions."""

    requested = {
        "year": normalize_year(year),
        "indicator": normalize_indicator(indicator),
        "status": normalize_status(status),
        "geography": normalize_geography(geography),
        "gender": normalize_gender(population),
        "age_group": normalize_age_group(age_group),
    }

    # Age group is required for safe statistical comparison.
    if any(value is None for value in requested.values()):
        return []

    matches = []

    for record in records:

        actual = {
            "year": normalize_year(record.get("year")),
            "indicator": normalize_indicator(record.get("indicator")),
            "status": normalize_status(record.get("status")),
            "geography": normalize_geography(record.get("geography")),
            "gender": normalize_gender(record.get("gender")),
            "age_group": normalize_age_group(record.get("age_group")),
        }

        if actual == requested:
            matches.append(record)

    return matches

def compare_documents(
    records,
    year,
    indicator,
    status="Usual Status",
    geography="All India",
    population="Persons",
    age_group="15 years and above",
):
    """Compare matching evidence across KB1, KB2 and KB3."""

    matches = find_matching_records(
        records=records,
        year=year,
        indicator=indicator,
        status=status,
        geography=geography,
        population=population,
        age_group=age_group,
    )

    source_files = ["kb1.pdf", "kb2.pdf", "kb3.pdf"]
    sources = []

    for source_file in source_files:

        source_records = [
            item for item in matches
            if item.get("source_file") == source_file
        ]

        if not source_records:
            continue

        unique_values = {
            round(float(item["value"]), 4)
            for item in source_records
        }

        if len(unique_values) != 1:
            return {
                "status": "SOURCE_INTERNAL_CONFLICT",
                "message": (
                    f"{source_file} contains multiple values "
                    "for the same requested dimensions."
                ),
                "sources": sources,
            }

        record = source_records[0]

        sources.append({
            "source_file": source_file,
            "page_number": record.get("page_number"),
            "value": float(record["value"]),
            "year": record.get("year"),
            "indicator": record.get("indicator"),
            "status": (
                "Usual Status (ps+ss)"
                if normalize_status(record.get("status")) == "Usual Status"
                else "CWS"
            ),
            "geography": record.get("geography"),
            "population": record.get("gender"),
            "age_group": record.get("age_group"),
            "unit": record.get("unit"),
        })

    missing_sources = [
        source for source in source_files
        if source not in [item["source_file"] for item in sources]
    ]

    if not sources:
        status_result = "NO_EVIDENCE"
        message = "No matching statistical evidence found."

    elif len(sources) == 1:
        status_result = "SINGLE_SOURCE"
        message = "Only 1 of 3 reports contains matching evidence."

    else:
        values = [item["value"] for item in sources]

        if max(values) - min(values) <= 0.0001:
            status_result = "AGREEMENT"
            message = (
                f"{len(sources)} of 3 reports agree. "
                f"Missing reports: {', '.join(missing_sources) or 'None'}"
            )
        else:
            status_result = "DISAGREEMENT"
            message = "Different reports contain different values."

    return {
        "status": status_result,
        "message": message,
        "year": normalize_year(year),
        "indicator": normalize_indicator(indicator),
        "statistical_status": normalize_status(status),
        "geography": normalize_geography(geography),
        "population": normalize_gender(population),
        "age_group": normalize_age_group(age_group),
        "sources": sources,
        "missing_sources": missing_sources,
    }

if __name__ == "__main__":

    records = load_unified_dataset()

    print("========== UNIFIED DATASET VERIFICATION ==========")
    print("Total records loaded:", len(records))

    test_cases = [
        ("2022-23", "UR", "Usual Status", "Persons", "15 years and above"),
        ("2022-23", "LFPR", "Usual Status", "Persons", "15 years and above"),
        ("2022-23", "WPR", "Usual Status", "Persons", "15 years and above"),
        ("2022-23", "UR", "CWS", "Persons", "15 years and above"),
        ("2023-24", "LFPR", "CWS", "Female", "15 years and above"),
    ]

    for year, indicator, status, population, age_group in test_cases:

        print("\n" + "-" * 55)
        print(
            f"Claim: {indicator} | {year} | "
            f"{status} | {population} | {age_group}"
        )

        result = compare_documents(
            records=records,
            year=year,
            indicator=indicator,
            status=status,
            population=population,
            age_group=age_group,
        )

        print("Status:", result["status"])
        print("Message:", result["message"])

        for source in result["sources"]:
            print(
                source["source_file"],
                "Page:", source["page_number"],
                "Value:", source["value"],
            )
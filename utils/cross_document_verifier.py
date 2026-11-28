
from verify_unified_dataset import (
    load_unified_dataset,
    compare_documents as compare_unified_documents,
)


def compare_documents(
    requested_year,
    requested_population="Persons",
    requested_indicator="UR",
    requested_status="Usual Status",
    requested_geography="All India",
    requested_age_group="15 years and above",
):
    """
    Compare matching statistical records across KB1, KB2 and KB3.
    Uses the unified structured evidence dataset.
    """

    records = load_unified_dataset()

    return compare_unified_documents(
        records=records,
        year=requested_year,
        indicator=requested_indicator,
        status=requested_status,
        geography=requested_geography,
        population=requested_population,
        age_group=requested_age_group or "15 years and above",
    )


if __name__ == "__main__":

    print("========== STRUCTURED CROSS-DOCUMENT VERIFICATION ==========")

    test_cases = [
        ("2022-23", "UR", "Usual Status", "Persons"),
        ("2022-23", "LFPR", "Usual Status", "Persons"),
        ("2022-23", "WPR", "Usual Status", "Persons"),
        ("2022-23", "UR", "CWS", "Persons"),
    ]

    for year, indicator, status, population in test_cases:

        print("\n" + "-" * 55)
        print(
            f"{indicator} | {year} | {status} | {population}"
        )

        result = compare_documents(
            requested_year=year,
            requested_indicator=indicator,
            requested_status=status,
            requested_population=population,
        )

        print("Status:", result["status"])
        print("Message:", result["message"])

        for source in result["sources"]:
            print(
                source["source_file"],
                "Page:", source["page_number"],
                "Value:", source["value"],
            )

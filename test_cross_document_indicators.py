
from utils.cross_document_verifier import compare_documents

test_cases = [
    {
        "indicator": "UR",
        "year": "2022-23",
        "population": "Persons",
        "status": "Usual Status",
        "geography": "All India",
        "age_group": "15 years and above",
    },
    {
        "indicator": "LFPR",
        "year": "2022-23",
        "population": "Persons",
        "status": "Usual Status",
        "geography": "All India",
        "age_group": "15 years and above",
    },
]

for case in test_cases:
    print("\n" + "=" * 55)
    print(f"TESTING: {case['indicator']}")
    print("=" * 55)

    result = compare_documents(
        requested_year=case["year"],
        requested_population=case["population"],
        requested_indicator=case["indicator"],
        requested_status=case["status"],
        requested_geography=case["geography"],
        requested_age_group=case["age_group"],
    )

    print("Status:", result["status"])
    print("Message:", result["message"])

    for source in result["sources"]:
        print(
            f"{source['source_file']} | "
            f"Year: {source['year']} | "
            f"Value: {source['value']}% | "
            f"Page: {source['page_number']}"
        )

    print("Missing sources:", result["missing_sources"])

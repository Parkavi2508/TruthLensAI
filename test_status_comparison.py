
from utils.cross_document_verifier import compare_documents

test_cases = [
    ("WPR", "Usual Status", 56.0),
    ("WPR", "CWS", 51.8),
    ("UR", "Usual Status", 3.2),
    ("UR", "CWS", 5.1),
    ("LFPR", "Usual Status", 57.9),
    ("LFPR", "CWS", 54.6),
]

passed = 0
failed = 0

for indicator, status, expected_value in test_cases:
    print("\n" + "=" * 55)
    print(f"Indicator: {indicator} | Status: {status}")
    print("=" * 55)

    result = compare_documents(
        requested_year="2022-23",
        requested_population="Persons",
        requested_indicator=indicator,
        requested_status=status,
        requested_geography="All India",
        requested_age_group="15 years and above",
    )

    actual_values = [
        source["value"] for source in result["sources"]
    ]

    correct = (
        result["status"] == "AGREEMENT"
        and len(actual_values) == 3
        and all(value == expected_value for value in actual_values)
    )

    print("Result:", result["status"])
    print("Expected value:", expected_value)
    print("Actual values:", actual_values)
    print("Message:", result["message"])

    if correct:
        print("TEST: PASS")
        passed += 1
    else:
        print("TEST: FAIL")
        failed += 1

print("\n" + "=" * 55)
print("FINAL TEST SUMMARY")
print("=" * 55)
print("Passed:", passed)
print("Failed:", failed)
print("Total:", len(test_cases))

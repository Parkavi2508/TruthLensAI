
from utils.retriever import verify_claim
from utils.claim_parser import parse_claim


test_cases = [
    {
        "name": "Correct WPR claim",
        "claim": (
            "According to PLFS 2022-23, the Worker Population "
            "Ratio (WPR) for persons aged 15 years and above "
            "in All India was 56.0% under Usual Status."
        ),
        "expected": "MATCH",
    },
    {
        "name": "Incorrect WPR claim",
        "claim": (
            "According to PLFS 2022-23, the Worker Population "
            "Ratio (WPR) for persons aged 15 years and above "
            "in All India was 60.0% under Usual Status."
        ),
        "expected": "MISMATCH",
    },
    {
        "name": "Usual Status with CWS value",
        "claim": (
            "According to PLFS 2022-23, the Worker Population "
            "Ratio (WPR) for persons aged 15 years and above "
            "in All India was 51.8% under Usual Status."
        ),
        "expected": "MISMATCH",
    },
    {
        "name": "Correct UR claim",
        "claim": (
            "According to PLFS 2022-23, the Unemployment Rate "
            "(UR) for persons aged 15 years and above in "
            "All India was 3.2% under Usual Status."
        ),
        "expected": "MATCH",
    },
    {
        "name": "Correct LFPR claim",
        "claim": (
            "According to PLFS 2022-23, the Labour Force "
            "Participation Rate (LFPR) for persons aged "
            "15 years and above in All India was 57.9% "
            "under Usual Status."
        ),
        "expected": "MATCH",
    },
    {
        "name": "Year with no indexed evidence",
        "claim": (
            "According to PLFS 2024-25, the Worker Population "
            "Ratio (WPR) for persons aged 15 years and above "
            "in All India was 56.0% under Usual Status."
    ),
        "expected": "INSUFFICIENT EVIDENCE",
    },

    {
        "name": "Correct CWS claim",
        "claim": (
            "According to PLFS 2022-23, the Worker Population "
            "Ratio (WPR) for persons aged 15 years and above "
            "in All India was 51.8% under Current Weekly Status."
        ),
        "expected": "MATCH",
    },
    {
        "name": "Incorrect CWS claim",
        "claim": (
            "According to PLFS 2022-23, the Worker Population "
            "Ratio (WPR) for persons aged 15 years and above "
            "in All India was 56.0% under Current Weekly Status."
        ),
        "expected": "MISMATCH",
    },

]


for test in test_cases:

    print("\n" + "=" * 75)
    print("TEST:", test["name"])
    print("=" * 75)

    claim_details = parse_claim(test["claim"])

    print("\nParsed claim:")
    for key, value in claim_details.items():
        print(f"{key}: {value}")

    print("\nVerification output:")

    verify_claim(
        test["claim"],
        claim_details
    )

    print("\nExpected result:", test["expected"])

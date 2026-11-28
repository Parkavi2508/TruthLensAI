
from verify_unified_dataset import (
    load_unified_dataset,
    compare_documents,
)


records = load_unified_dataset()


print("========== TEST 1: NORMAL AGREEMENT ==========")

result = compare_documents(
    records=records,
    year="2022-23",
    indicator="UR",
    status="Usual Status",
    population="Persons",
)

print("Status:", result["status"])


print("\n========== TEST 2: MISSING EVIDENCE ==========")

result = compare_documents(
    records=records,
    year="2025-26",
    indicator="UR",
    status="Usual Status",
    population="Persons",
)

print("Status:", result["status"])


print("\n========== TEST 3: INVALID INDICATOR ==========")

result = compare_documents(
    records=records,
    year="2022-23",
    indicator="GDP",
    status="Usual Status",
    population="Persons",
)

print("Status:", result["status"])




print("\n========== TEST 4: SIMULATED SOURCE CONFLICT ==========")

test_records = [dict(record) for record in records]

modified_count = 0

for record in test_records:
    if (
        record.get("source_file") == "kb3.pdf"
        and record.get("year") == "2022-23"
        and record.get("indicator") == "UR"
        and record.get("status") == "Usual Status"
        and record.get("geography") == "Rural+Urban"
        and record.get("gender") == "Person"
    ):
        record["value"] = 9.9
        modified_count += 1

print("Modified records:", modified_count)

result = compare_documents(
    records=test_records,
    year="2022-23",
    indicator="UR",
    status="Usual Status",
    population="Persons",
)

for source in result["sources"]:
    print(source["source_file"], ":", source["value"])

print("Status:", result["status"])
print("Message:", result["message"])


print("\n========== INSPECT ACTUAL KB3 RECORD ==========")

for record in records:
    if (
        record.get("source_file") == "kb3.pdf"
        and record.get("year") == "2022-23"
        and record.get("indicator") == "UR"
    ):
        print(record)
        break
print("\n========== ALL KB3 UR RECORDS FOR 2022-23 ==========")

for record in records:
    if (
        record.get("source_file") == "kb3.pdf"
        and record.get("year") == "2022-23"
        and record.get("indicator") == "UR"
    ):
        print(
            "Status:", repr(record.get("status")),
            "| Geography:", repr(record.get("geography")),
            "| Gender:", repr(record.get("gender")),
            "| Value:", record.get("value")
        )
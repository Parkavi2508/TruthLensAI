
from utils.cross_document_verifier import compare_documents

result = compare_documents(
    requested_year="2022-23",
    requested_population="Persons",
    requested_indicator="WPR",
    requested_status="Usual Status",
    requested_geography="All India",
    requested_age_group="15 years and above",
)

print("\n========== WPR CROSS-DOCUMENT TEST ==========")

print("Status:", result["status"])
print("Message:", result["message"])

print("\nSource-wise evidence:")

for source in result["sources"]:
    print(
        f"Source: {source['source_file']} | "
        f"Year: {source['year']} | "
        f"Indicator: {source['indicator']} | "
        f"Value: {source['value']}% | "
        f"Page: {source['page_number']}"
    )

print("\nMissing sources:", result["missing_sources"])

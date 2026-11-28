
import json

from utils.advanced_chunker import extract_document_year

with open(
    "data/processed/extracted_text.json",
    "r",
    encoding="utf-8"
) as file:
    pages = json.load(file)

kb3_pages = [
    p for p in pages
    if p.get("source_file") == "kb3.pdf"
]

kb3_pages.sort(
    key=lambda p: p.get("page_number", 0)
)

previous_year = None

print("=" * 80)
print("YEAR TRANSITIONS IN kb3.pdf")
print("=" * 80)

for page in kb3_pages:

    page_number = page.get("page_number")
    text = page.get("text", "")

    year = extract_document_year(text)

    if year and year != previous_year:

        print(
            f"\nTRANSITION at page {page_number}: "
            f"{previous_year} -> {year}"
        )

        print("Evidence:", text[-150:].replace("\n", " "))

    if year:
        previous_year = year

print("\n" + "=" * 80)
print("PAGES WITHOUT DETECTED FOOTER YEAR")
print("=" * 80)

missing_pages = [
    p.get("page_number")
    for p in kb3_pages
    if not extract_document_year(p.get("text", ""))
]

print(missing_pages)

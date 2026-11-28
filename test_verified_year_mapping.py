
import json

from utils.advanced_chunker import extract_document_year

# Verified ranges for kb3.pdf based on inspected PDF pages.
VERIFIED_RANGES = [
    (1, 402, "2023-24"),
    (403, 405, "2022-23"),
    (406, 562, "2023-24"),
    (563, 563, "2022-23"),
    (564, 569, "2023-24"),
    (571, 572, "2023-24"),
]


def get_verified_year(source, page_number):

    if source != "kb3.pdf":
        return None

    for start, end, year in VERIFIED_RANGES:

        if start <= page_number <= end:
            return year

    return None


with open(
    "data/processed/extracted_text.json",
    "r",
    encoding="utf-8"
) as file:
    pages = json.load(file)


targets = [
    3, 16, 29, 59, 60,
    238, 239, 246, 247,
    402, 403, 404, 405, 406,
    484, 485, 502, 503, 508, 536,
    537, 538, 539, 551, 552,
    563, 564, 570, 571, 572
]

for page in pages:

    if (
        page.get("source_file") == "kb3.pdf"
        and page.get("page_number") in targets
    ):

        source = page.get("source_file")
        number = page.get("page_number")
        text = page.get("text", "")

        footer_year = extract_document_year(text)
        fallback_year = get_verified_year(source, number)

        final_year = (
            footer_year
            if footer_year
            else fallback_year
        )

        year_source = (
            "page_footer"
            if footer_year
            else "verified_page_range"
            if fallback_year
            else "unknown"
        )

        print(
            f"Page {number:>3} | "
            f"Footer: {str(footer_year):<8} | "
            f"Assigned: {str(final_year):<8} | "
            f"Source: {year_source}"
        )

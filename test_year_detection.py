
import json

from utils.advanced_chunker import (
    extract_document_year,
    classify_page_type
)

with open(
    "data/processed/extracted_text.json",
    "r",
    encoding="utf-8"
) as file:
    pages = json.load(file)

targets = [
    238, 239, 246, 247,
    403, 404, 405,
    508, 537, 551, 563,
    571, 572
]

for page in pages:

    if (
        page.get("source_file") == "kb3.pdf"
        and page.get("page_number") in targets
    ):

        text = page.get("text", "")

        year = extract_document_year(text)
        page_type = classify_page_type(text)

        footer = text[-100:].replace("\n", " ")

        print("-" * 70)
        print("Page:", page.get("page_number"))
        print("Year:", year)
        print("Type:", page_type)
        print("Footer:", footer)

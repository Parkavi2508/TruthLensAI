
import json
from pathlib import Path

file_path = Path("data/processed/extracted_text.json")

with file_path.open("r", encoding="utf-8") as file:
    pages = json.load(file)

print("TOTAL PAGES:", len(pages))

print("\n========== OCR RESULTS ==========")

for page in pages:
    if page.get("extraction_method") == "ocr":
        print("\nSource:", page["source_file"])
        print("Page:", page["page_number"])
        print("Characters:", len(page["text"]))
        print("Extracted text:")
        print(page["text"][:700])
        print("-" * 50)

print("\n========== EMPTY PAGES ==========")

for page in pages:
    if page.get("extraction_method") == "empty":
        print(page["source_file"], "| Page:", page["page_number"])


from pathlib import Path
import json
# pyrefly: ignore [missing-import]
import pdfplumber


PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FOLDER = PROJECT_ROOT / "data" / "raw_reports"
PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"


def extract_tables_from_pdf(pdf_path):
    """Extract tables from every page of a PDF."""

    extracted_tables = []

    with pdfplumber.open(pdf_path) as pdf:

        for page_number, page in enumerate(pdf.pages, start=1):

            tables = page.extract_tables()

            for table_number, table in enumerate(tables, start=1):

                # Remove completely empty rows
                cleaned_table = [
                    [cell.strip() if cell else "" for cell in row]
                    for row in table
                    if row and any(cell and cell.strip() for cell in row)
                ]

                if cleaned_table:
                    extracted_tables.append({
                        "source_file": pdf_path.name,
                        "page_number": page_number,
                        "table_number": table_number,
                        "rows": cleaned_table
                    })

    return extracted_tables


def process_all_tables():

    PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(RAW_FOLDER.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found.")
        return

    all_tables = []

    for pdf_path in pdf_files:

        print(f"Extracting tables from: {pdf_path.name}")

        try:
            tables = extract_tables_from_pdf(pdf_path)
            all_tables.extend(tables)

            print(f"  Tables found: {len(tables)}")

        except Exception as error:
            print(f"  Error: {error}")

    output_file = PROCESSED_FOLDER / "extracted_tables.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(all_tables, file, indent=4, ensure_ascii=False)

    print("\nTable extraction completed.")
    print(f"Total tables extracted: {len(all_tables)}")
    print(f"Saved to: {output_file}")


if __name__ == "__main__":
    process_all_tables()

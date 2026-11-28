
from pathlib import Path
import json
import os
import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FOLDER = PROJECT_ROOT / "data" / "raw_reports"
PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"

# Tesseract installation paths
TESSERACT_FOLDER = Path(r"C:\Program Files\Tesseract-OCR")
TESSERACT_EXE = TESSERACT_FOLDER / "tesseract.exe"
TESSDATA_FOLDER = TESSERACT_FOLDER / "tessdata"

# Make Tesseract accessible to PyMuPDF in this Python process
if TESSERACT_EXE.exists():
    os.environ["PATH"] = (
        str(TESSERACT_FOLDER) + os.pathsep + os.environ.get("PATH", "")
    )


def extract_pdf_text(pdf_path):
    extracted_pages = []

    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):

            # First, try normal PDF text extraction
            text = page.get_text("text").strip()
            extraction_method = "normal"

            # Use OCR when extracted text is missing or extremely short
            if len(text) < 40:
                try:
                    text_page = page.get_textpage_ocr(
                        language="eng+hin",
                        dpi=200,
                        full=True,
                        tessdata=str(TESSDATA_FOLDER)
                    )

                    ocr_text = page.get_text(
                        "text",
                        textpage=text_page
                    ).strip()

                    if ocr_text:
                        text = ocr_text
                        extraction_method = "ocr"
                    else:
                        extraction_method = "empty"

                except Exception as error:
                    print(
                        f"  OCR failed on page {page_number}: {error}"
                    )
                    extraction_method = "ocr_failed"

            extracted_pages.append({
                "source_file": pdf_path.name,
                "page_number": page_number,
                "text": text,
                "extraction_method": extraction_method
            })

    return extracted_pages


def process_all_pdfs():
    PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)

    if not TESSERACT_EXE.exists():
        print("Tesseract executable not found.")
        return

    pdf_files = sorted(RAW_FOLDER.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found in data/raw_reports.")
        return

    all_pages = []

    for pdf_path in pdf_files:
        print(f"\nProcessing: {pdf_path.name}")

        try:
            pages = extract_pdf_text(pdf_path)
            all_pages.extend(pages)

            normal_count = sum(
                1 for page in pages
                if page["extraction_method"] == "normal"
            )

            ocr_count = sum(
                1 for page in pages
                if page["extraction_method"] == "ocr"
            )

            empty_count = sum(
                1 for page in pages
                if page["extraction_method"] == "empty"
            )

            failed_count = sum(
                1 for page in pages
                if page["extraction_method"] == "ocr_failed"
            )

            print(f"  Total pages: {len(pages)}")
            print(f"  Normal extraction: {normal_count}")
            print(f"  OCR extraction: {ocr_count}")
            print(f"  Empty pages: {empty_count}")
            print(f"  OCR failures: {failed_count}")

        except Exception as error:
            print(f"  Could not process {pdf_path.name}: {error}")

    output_file = PROCESSED_FOLDER / "extracted_text.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(
            all_pages,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nPDF extraction completed.")
    print(f"Total pages processed: {len(all_pages)}")
    print(f"Output saved to: {output_file}")


if __name__ == "__main__":
    process_all_pdfs()

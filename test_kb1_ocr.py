
import pymupdf
from pathlib import Path

pdf_path = Path("data/raw_reports/kb1.pdf")
output_folder = Path("data/processed/kb1_ocr_300dpi")
output_folder.mkdir(parents=True, exist_ok=True)

with pymupdf.open(pdf_path) as pdf:
    for page_number, page in enumerate(pdf, start=1):
        print(f"Processing page {page_number}/{len(pdf)}")

        try:
            text_page = page.get_textpage_ocr(
                language="eng",
                dpi=300,
                full=True,
                tessdata=r"C:\Program Files\Tesseract-OCR\tessdata"
            )

            text = page.get_text("text", textpage=text_page)

            output_file = output_folder / f"page_{page_number}.txt"
            output_file.write_text(text, encoding="utf-8")

            print(f"  Characters extracted: {len(text)}")

        except Exception as error:
            print(f"  OCR failed: {error}")

print("\nKB1 OCR testing completed.")
print("Output folder:", output_folder)

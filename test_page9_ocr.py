
import pymupdf
from pathlib import Path

pdf_path = Path("data/raw_reports/kb1.pdf")

with pymupdf.open(pdf_path) as pdf:
    page = pdf[8]

    print("Testing OCR on kb1.pdf, page 9...")

    text_page = page.get_textpage_ocr(
        language="eng",
        dpi=300,
        full=True,
        tessdata=r"C:\Program Files\Tesseract-OCR\tessdata"
    )

    extracted_text = page.get_text("text", textpage=text_page)

    print("\n========== OCR RESULT ==========\n")
    print(extracted_text)

    output_path = Path("data/processed/page9_ocr_300dpi.txt")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(extracted_text, encoding="utf-8")

    print("\nSaved OCR output to:", output_path)

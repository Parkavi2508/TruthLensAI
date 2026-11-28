
from pathlib import Path
import re

folder = Path("data/processed/kb1_ocr_300dpi")

for file in sorted(folder.glob("*.txt")):
    text = file.read_text(encoding="utf-8")

    numbers = re.findall(r"\b\d+(?:\.\d+)?\b", text)

    print(f"\n{file.name}")
    print("Total numbers detected:", len(numbers))
    print("Sample numbers:", numbers[:30])

print("\nNumerical OCR validation scan completed.")

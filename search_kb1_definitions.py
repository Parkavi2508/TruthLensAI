from pathlib import Path

OCR_FOLDER = Path("data/processed/kb1_ocr_300dpi")

KEYWORDS = [
    "15 years",
    "15 year",
    "age group",
    "usual status",
    "current weekly status",
    "CWS",
    "age",
    "population",
    "reference week",
]

for page in range(1, 17):
    file_path = OCR_FOLDER / f"page_{page}.txt"

    if not file_path.exists():
        continue

    text = file_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    matches = []

    for index, line in enumerate(lines):
        if any(keyword.lower() in line.lower() for keyword in KEYWORDS):
            start = max(0, index - 1)
            end = min(len(lines), index + 3)

            matches.extend(lines[start:end])

    if matches:
        print("\n" + "=" * 60)
        print(f"PAGE {page} — POSSIBLE DEFINITIONS")
        print("=" * 60)

        # Remove repeated lines while preserving order
        for line in dict.fromkeys(matches):
            print(line)
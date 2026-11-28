
from pathlib import Path
import json
import re


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"

INPUT_FILE = PROCESSED_FOLDER / "document_chunks.json"
OUTPUT_FILE = PROCESSED_FOLDER / "document_chunks_with_metadata.json"


def detect_year(filename):
    """Try to identify a survey year from the PDF filename."""

    match = re.search(
        r"(20\d{2})[-_ ]?(20\d{2})",
        filename
    )

    if match:
        return f"{match.group(1)}-{match.group(2)}"

    return "Unknown"


def detect_indicator(text):
    """Identify common PLFS statistical indicators."""

    text_lower = text.lower()

    if "unemployment rate" in text_lower or re.search(r"\bur\b", text_lower):
        return "Unemployment Rate (UR)"

    if (
        "labour force participation rate" in text_lower
        or "labor force participation rate" in text_lower
        or re.search(r"\blfpr\b", text_lower)
    ):
        return "Labour Force Participation Rate (LFPR)"

    if (
        "worker population ratio" in text_lower
        or re.search(r"\bwpr\b", text_lower)
    ):
        return "Worker Population Ratio (WPR)"

    return "Not identified"


def add_metadata(chunk):
    """Attach basic source and statistical metadata to a chunk."""

    content = chunk.get("content", "")
    filename = chunk.get("source_file", "")

    metadata = {
        "survey_year": detect_year(filename),
        "indicator": detect_indicator(content),
        "source_file": filename,
        "page_number": chunk.get("page_number"),
        "table_number": chunk.get("table_number"),
        "chunk_type": chunk.get("chunk_type"),
        "publisher": "Ministry of Statistics and Programme Implementation",
        "domain": "Indian Employment and Unemployment Statistics"
    }

    return {
        **chunk,
        "metadata": metadata
    }


def process_metadata():

    if not INPUT_FILE.exists():
        print("document_chunks.json not found.")
        return

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        chunks = json.load(file)

    enriched_chunks = [
        add_metadata(chunk)
        for chunk in chunks
    ]

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            enriched_chunks,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Metadata processing completed.")
    print(f"Total enriched chunks: {len(enriched_chunks)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    process_metadata()

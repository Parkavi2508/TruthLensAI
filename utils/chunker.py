
from pathlib import Path
import json


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"

TEXT_FILE = PROCESSED_FOLDER / "extracted_text.json"
TABLE_FILE = PROCESSED_FOLDER / "extracted_tables.json"
OUTPUT_FILE = PROCESSED_FOLDER / "document_chunks.json"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def split_text(text):
    """Split text into overlapping character-based chunks."""

    chunks = []

    start = 0

    while start < len(text):
        end = start + CHUNK_SIZE

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - CHUNK_OVERLAP

    return chunks


def create_text_chunks():
    """Create chunks from extracted PDF text."""

    if not TEXT_FILE.exists():
        print("extracted_text.json not found.")
        return []

    with TEXT_FILE.open("r", encoding="utf-8") as file:
        pages = json.load(file)

    text_chunks = []

    for page in pages:

        page_text = page.get("text", "")

        if not page_text.strip():
            continue

        chunks = split_text(page_text)

        for index, chunk in enumerate(chunks, start=1):

            text_chunks.append({
                "chunk_id": (
                    f"{page['source_file']}_"
                    f"page_{page['page_number']}_"
                    f"text_{index}"
                ),
                "chunk_type": "text",
                "source_file": page["source_file"],
                "page_number": page["page_number"],
                "content": chunk
            })

    return text_chunks


def create_table_chunks():
    """Create separate chunks for extracted tables."""

    if not TABLE_FILE.exists():
        print("extracted_tables.json not found.")
        return []

    with TABLE_FILE.open("r", encoding="utf-8") as file:
        tables = json.load(file)

    table_chunks = []

    for table in tables:

        rows = table.get("rows", [])

        # Convert table rows into readable text
        table_text = "\n".join(
            " | ".join(str(cell) for cell in row)
            for row in rows
        )

        if not table_text.strip():
            continue

        table_chunks.append({
            "chunk_id": (
                f"{table['source_file']}_"
                f"page_{table['page_number']}_"
                f"table_{table['table_number']}"
            ),
            "chunk_type": "table",
            "source_file": table["source_file"],
            "page_number": table["page_number"],
            "table_number": table["table_number"],
            "content": table_text
        })

    return table_chunks


def process_documents():

    PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)

    text_chunks = create_text_chunks()
    table_chunks = create_table_chunks()

    all_chunks = text_chunks + table_chunks

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            all_chunks,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Document chunking completed.")
    print(f"Text chunks: {len(text_chunks)}")
    print(f"Table chunks: {len(table_chunks)}")
    print(f"Total chunks: {len(all_chunks)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    process_documents()

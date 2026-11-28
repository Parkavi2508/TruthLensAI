
from pathlib import Path
import json
import re


# ------------------------------------------------
# Project paths and configuration
# ------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"

TEXT_FILE = PROCESSED_FOLDER / "extracted_text.json"
TABLE_FILE = PROCESSED_FOLDER / "extracted_tables.json"

OUTPUT_FILE = PROCESSED_FOLDER / "three_strategy_chunks.json"

FIXED_CHUNK_SIZE = 1200
FIXED_OVERLAP = 200

SEMANTIC_MAX_SIZE = 1800


# ------------------------------------------------
# Verified year ranges
# ------------------------------------------------

# These ranges are manually verified for kb3.pdf only.
# Do not apply them to other PDF documents.

VERIFIED_YEAR_RANGES = {
    "kb3.pdf": [
        (1, 402, "2023-24"),
        (403, 405, "2022-23"),
        (406, 562, "2023-24"),
        (563, 563, "2022-23"),
        (564, 569, "2023-24"),
        (571, 572, "2023-24"),
    ]
}


# ------------------------------------------------
# Chunk ID
# ------------------------------------------------

def make_chunk_id(source, page, strategy, number):
    return f"{source}_p{page}_{strategy}_{number}"


# ------------------------------------------------
# Extract and validate annual report year
# ------------------------------------------------

def extract_document_year(text):
    """
    Extract only a valid PLFS annual report year.

    Examples:
        2022-23   -> 2022-23
        2023-2024 -> 2023-24
        2023-20   -> None
    """

    pattern = (
        r"Annual\s+Report\s*,\s*PLFS\s*,\s*"
        r"(20\d{2})\s*[-–]\s*(\d{2,4})"
    )

    matches = re.findall(pattern, text, re.IGNORECASE)

    valid_years = set()

    for start, end in matches:

        start_year = int(start)

        if len(end) == 2:

            expected_end = (start_year + 1) % 100

            if int(end) == expected_end:
                valid_years.add(f"{start_year}-{end}")

        elif len(end) == 4:

            if int(end) == start_year + 1:
                valid_years.add(f"{start_year}-{end[-2:]}")

    # Return only when exactly one valid year is detected.

    if len(valid_years) == 1:
        return valid_years.pop()

    return None


# ------------------------------------------------
# Verified page-range year lookup
# ------------------------------------------------

def get_verified_year(source_file, page_number):
    """
    Return a manually verified year for a specific
    source PDF and page number.

    Returns None if no verified mapping exists.
    """

    source_file = Path(source_file).name

    ranges = VERIFIED_YEAR_RANGES.get(source_file, [])

    for start_page, end_page, year in ranges:

        if start_page <= page_number <= end_page:
            return year

    return None


# ------------------------------------------------
# Resolve year using evidence priority
# ------------------------------------------------

def resolve_document_year(source_file, page_number, page_text):
    """
    Priority:

    1. Explicit valid year printed on the page.
    2. Verified page-range mapping.
    3. Unknown.

    Returns:
        document_year
        year_source
        year_confidence
    """

    # Priority 1: Explicit page-footer year.

    footer_year = extract_document_year(page_text)

    if footer_year:

        return (
            footer_year,
            "page_footer",
            "high"
        )

    # Priority 2: Verified document structure.

    verified_year = get_verified_year(
        source_file,
        page_number
    )

    if verified_year:

        return (
            verified_year,
            "verified_page_range",
            "verified_context"
        )

    # Priority 3: No reliable evidence.

    return (
        None,
        "not_detected",
        "unknown"
    )


# ------------------------------------------------
# Classify page content
# ------------------------------------------------

def classify_page_type(text):

    content = text.lower()

    # 1. Questionnaires and feedback forms.

    if (
        "schedule 10.4" in content
        or "feedback form" in content
        or "questionnaire" in content
        or "first visit and revisit" in content
    ):
        return "questionnaire_or_feedback"

    # 2. Statistical tables.

    if re.search(
        r"\btable\s*\(\s*\d+\s*\)",
        content
    ):
        return "statistical_table"

    if re.search(
        r"\btable\s+\d+\b",
        content
    ):
        return "statistical_table"

    # 3. Appendix and methodology.

    if (
        "sample design and estimation procedure" in content
        or "concepts and definitions" in content
        or re.search(
            r"\bappendix\s+[a-z]\b",
            content
        )
    ):
        return "appendix_or_methodology"

    # 4. General content.

    return "general_text"


# ------------------------------------------------
# Common metadata
# ------------------------------------------------

def create_year_metadata(
    document_year,
    content,
    year_source="not_detected",
    year_confidence="unknown"
):

    return {
        "document_year": document_year,
        "year_source": year_source,
        "year_confidence": year_confidence,
        "data_reference_year": None,
        "page_type": classify_page_type(content)
    }


# ------------------------------------------------
# Strategy 1: Fixed-size chunking
# ------------------------------------------------

def fixed_size_chunking(
    text,
    source,
    page,
    document_year=None,
    year_source="not_detected",
    year_confidence="unknown"
):

    chunks = []

    start = 0
    number = 1

    while start < len(text):

        end = start + FIXED_CHUNK_SIZE

        content = text[start:end].strip()

        if content:

            chunk = {
                "chunk_id": make_chunk_id(
                    source,
                    page,
                    "fixed",
                    number
                ),

                "chunk_type": "text",
                "strategy": "fixed_size",

                "source_file": source,
                "page_number": page,

                "content": content,

                **create_year_metadata(
                    document_year,
                    content,
                    year_source,
                    year_confidence
                )
            }

            chunks.append(chunk)

            number += 1

        if end >= len(text):
            break

        start = end - FIXED_OVERLAP

    return chunks


# ------------------------------------------------
# Strategy 2: Semantic-style paragraph chunking
# ------------------------------------------------

def semantic_chunking(
    text,
    source,
    page,
    document_year=None,
    year_source="not_detected",
    year_confidence="unknown"
):

    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text)
        if paragraph.strip()
    ]

    chunks = []

    current_group = []
    current_length = 0

    number = 1

    for paragraph in paragraphs:

        paragraph_length = len(paragraph)

        if (
            current_group
            and current_length + paragraph_length
            > SEMANTIC_MAX_SIZE
        ):

            content = "\n\n".join(current_group)

            chunk = {
                "chunk_id": make_chunk_id(
                    source,
                    page,
                    "semantic",
                    number
                ),

                "chunk_type": "text",
                "strategy": "semantic_paragraph",

                "source_file": source,
                "page_number": page,

                "content": content,

                **create_year_metadata(
                    document_year,
                    content,
                    year_source,
                    year_confidence
                )
            }

            chunks.append(chunk)

            number += 1

            current_group = []
            current_length = 0

        current_group.append(paragraph)

        current_length += paragraph_length

    # Preserve the final paragraph group.

    if current_group:

        content = "\n\n".join(current_group)

        chunk = {
            "chunk_id": make_chunk_id(
                source,
                page,
                "semantic",
                number
            ),

            "chunk_type": "text",
            "strategy": "semantic_paragraph",

            "source_file": source,
            "page_number": page,

            "content": content,

            **create_year_metadata(
                document_year,
                content,
                year_source,
                year_confidence
            )
        }

        chunks.append(chunk)

    return chunks


# ------------------------------------------------
# Strategy 3: Table-aware chunking
# ------------------------------------------------

def table_aware_chunking(
    table,
    document_year=None,
    year_source="not_detected",
    year_confidence="unknown"
):

    rows = table.get("rows", [])

    if not rows:
        return []

    source = table.get("source_file", "unknown")

    page = table.get("page_number", 0)

    table_number = table.get("table_number", 0)

    header = rows[0]

    data_rows = rows[1:] if len(rows) > 1 else []

    chunks = []

    rows_per_chunk = 20

    for start in range(0, len(data_rows), rows_per_chunk):

        selected_rows = data_rows[
            start:start + rows_per_chunk
        ]

        content_rows = [header] + selected_rows

        content = "\n".join(
            " | ".join(str(cell) for cell in row)
            for row in content_rows
        )

        chunk = {
            "chunk_id": (
                f"{source}_p{page}_table{table_number}_"
                f"{start // rows_per_chunk + 1}"
            ),

            "chunk_type": "table",
            "strategy": "table_aware",

            "source_file": source,
            "page_number": page,
            "table_number": table_number,

            "content": content,

            **create_year_metadata(
                document_year,
                content,
                year_source,
                year_confidence
            )
        }

        chunks.append(chunk)

    # Preserve header-only tables.

    if not data_rows:

        content = " | ".join(
            str(cell) for cell in header
        )

        chunk = {
            "chunk_id": (
                f"{source}_p{page}_table{table_number}_1"
            ),

            "chunk_type": "table",
            "strategy": "table_aware",

            "source_file": source,
            "page_number": page,
            "table_number": table_number,

            "content": content,

            **create_year_metadata(
                document_year,
                content,
                year_source,
                year_confidence
            )
        }

        chunks.append(chunk)

    return chunks


# ------------------------------------------------
# Run all three strategies
# ------------------------------------------------

def process_all_strategies():

    if not TEXT_FILE.exists() or not TABLE_FILE.exists():

        print("Required extracted JSON files are missing.")

        print(
            "Run the PDF and table extraction modules first."
        )

        return

    # Load extracted PDF pages.

    with TEXT_FILE.open("r", encoding="utf-8") as file:
        pages = json.load(file)

    # Load extracted tables.

    with TABLE_FILE.open("r", encoding="utf-8") as file:
        tables = json.load(file)

    all_chunks = []

    # --------------------------------------------
    # Build page-level metadata lookup
    # --------------------------------------------

    page_metadata_map = {}

    for page in pages:

        source = page.get("source_file", "unknown")

        page_number = page.get("page_number", 0)

        page_text = page.get("text", "")

        document_year, year_source, year_confidence = (
            resolve_document_year(
                source,
                page_number,
                page_text
            )
        )

        page_metadata_map[(source, page_number)] = {
            "document_year": document_year,
            "year_source": year_source,
            "year_confidence": year_confidence
        }

    # --------------------------------------------
    # Fixed-size and semantic chunking
    # --------------------------------------------

    for page in pages:

        text = page.get("text", "")

        if not text.strip():
            continue

        source = page.get("source_file", "unknown")

        page_number = page.get("page_number", 0)

        metadata = page_metadata_map.get(
            (source, page_number),
            {}
        )

        document_year = metadata.get("document_year")

        year_source = metadata.get(
            "year_source",
            "not_detected"
        )

        year_confidence = metadata.get(
            "year_confidence",
            "unknown"
        )

        # Fixed-size strategy.

        all_chunks.extend(
            fixed_size_chunking(
                text,
                source,
                page_number,
                document_year,
                year_source,
                year_confidence
            )
        )

        # Semantic paragraph strategy.

        all_chunks.extend(
            semantic_chunking(
                text,
                source,
                page_number,
                document_year,
                year_source,
                year_confidence
            )
        )

    # --------------------------------------------
    # Table-aware chunking
    # --------------------------------------------

    for table in tables:

        source = table.get("source_file", "unknown")

        page_number = table.get("page_number", 0)

        metadata = page_metadata_map.get(
            (source, page_number),
            {}
        )

        document_year = metadata.get("document_year")

        year_source = metadata.get(
            "year_source",
            "not_detected"
        )

        year_confidence = metadata.get(
            "year_confidence",
            "unknown"
        )

        all_chunks.extend(
            table_aware_chunking(
                table,
                document_year,
                year_source,
                year_confidence
            )
        )

    # --------------------------------------------
    # Save generated chunks
    # --------------------------------------------

    PROCESSED_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            all_chunks,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nThree-strategy chunking completed.")

    # --------------------------------------------
    # Strategy distribution
    # --------------------------------------------

    for strategy in [
        "fixed_size",
        "semantic_paragraph",
        "table_aware"
    ]:

        count = sum(
            1
            for chunk in all_chunks
            if chunk["strategy"] == strategy
        )

        print(f"{strategy}: {count} chunks")

    print(f"Total chunks: {len(all_chunks)}")

    print(f"Output: {OUTPUT_FILE}")

    # --------------------------------------------
    # Document year distribution
    # --------------------------------------------

    year_counts = {}

    for chunk in all_chunks:

        year = chunk.get("document_year") or "Unknown"

        year_counts[year] = (
            year_counts.get(year, 0) + 1
        )

    print("\nDocument year distribution:")

    for year, count in sorted(year_counts.items()):

        print(f"{year}: {count} chunks")

    # --------------------------------------------
    # Year source distribution
    # --------------------------------------------

    source_counts = {}

    for chunk in all_chunks:

        source = chunk.get("year_source", "unknown")

        source_counts[source] = (
            source_counts.get(source, 0) + 1
        )

    print("\nYear source distribution:")

    for source, count in sorted(source_counts.items()):

        print(f"{source}: {count} chunks")

    # --------------------------------------------
    # Confidence distribution
    # --------------------------------------------

    confidence_counts = {}

    for chunk in all_chunks:

        confidence = chunk.get(
            "year_confidence",
            "unknown"
        )

        confidence_counts[confidence] = (
            confidence_counts.get(confidence, 0) + 1
        )

    print("\nYear confidence distribution:")

    for confidence, count in sorted(
        confidence_counts.items()
    ):

        print(f"{confidence}: {count} chunks")


# ------------------------------------------------
# Main
# ------------------------------------------------

if __name__ == "__main__":

    process_all_strategies()

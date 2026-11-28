
from pathlib import Path
import json
import re
import unicodedata
from collections import Counter


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"

INPUT_FILE = PROCESSED_FOLDER / "three_strategy_chunks.json"
REPORT_FILE = PROCESSED_FOLDER / "chunk_validation_report.json"


def load_chunks():
    """Load chunks from JSON safely."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    # Support either a list or a dictionary containing chunks.
    if isinstance(data, list):
        return data

    if isinstance(data, dict) and isinstance(data.get("chunks"), list):
        return data["chunks"]

    raise ValueError(
        "Unexpected JSON structure. Expected a list of chunks "
        "or a dictionary containing a 'chunks' list."
    )


def check_encoding(content):
    """Detect common signs of text extraction corruption."""

    suspicious_patterns = [
        "\uFFFD",       # Unicode replacement character
        "Ã",
        "Â",
        "â€",
        "ðŸ",
        "Ð",
        "Ñ"
    ]

    return any(pattern in content for pattern in suspicious_patterns)


def validate_chunks(chunks):

    report = {
        "total_chunks": len(chunks),
        "valid_chunks": 0,
        "invalid_chunks": 0,
        "empty_content": 0,
        "missing_chunk_id": 0,
        "duplicate_chunk_ids": [],
        "duplicate_content": 0,
        "missing_source_file": 0,
        "invalid_page_numbers": 0,
        "missing_strategy": 0,
        "missing_chunk_type": 0,
        "encoding_warnings": 0,
        "empty_table_chunks": 0,
        "strategy_distribution": {},
        "chunk_type_distribution": {},
        "issues": []
    }

    seen_ids = set()
    seen_content = set()

    strategy_counts = Counter()
    type_counts = Counter()

    for index, chunk in enumerate(chunks):

        issues = []

        if not isinstance(chunk, dict):
            report["invalid_chunks"] += 1
            report["issues"].append({
                "record_index": index,
                "problems": ["Chunk is not a JSON object"]
            })
            continue

        chunk_id = chunk.get("chunk_id")
        content = chunk.get("content")
        source = chunk.get("source_file")
        page = chunk.get("page_number")
        strategy = chunk.get("strategy")
        chunk_type = chunk.get("chunk_type")

        # Check chunk ID
        if not isinstance(chunk_id, str) or not chunk_id.strip():
            report["missing_chunk_id"] += 1
            issues.append("Missing chunk ID")
        elif chunk_id in seen_ids:
            report["duplicate_chunk_ids"].append(chunk_id)
            issues.append("Duplicate chunk ID")
        else:
            seen_ids.add(chunk_id)

        # Check content
        if not isinstance(content, str) or not content.strip():
            report["empty_content"] += 1
            issues.append("Empty or invalid content")

        else:
            normalized = re.sub(r"\s+", " ", content).strip()

            if normalized in seen_content:
                report["duplicate_content"] += 1

            seen_content.add(normalized)

            if check_encoding(content):
                report["encoding_warnings"] += 1
                issues.append("Possible text encoding corruption")

        # Check source filename
        if not isinstance(source, str) or not source.strip():
            report["missing_source_file"] += 1
            issues.append("Missing source filename")

        # Check page number
        if (
            isinstance(page, bool)
            or not isinstance(page, int)
            or page < 1
        ):
            report["invalid_page_numbers"] += 1
            issues.append("Invalid page number")

        # Check strategy
        if not isinstance(strategy, str) or not strategy.strip():
            report["missing_strategy"] += 1
            issues.append("Missing chunking strategy")
        else:
            strategy_counts[strategy] += 1

        # Check chunk type
        if not isinstance(chunk_type, str) or not chunk_type.strip():
            report["missing_chunk_type"] += 1
            issues.append("Missing chunk type")
        else:
            type_counts[chunk_type] += 1

            if chunk_type == "table":
                if not isinstance(content, str) or not content.strip():
                    report["empty_table_chunks"] += 1
                    issues.append("Empty table content")

        # Record issues
        if issues:
            report["invalid_chunks"] += 1

            report["issues"].append({
                "record_index": index,
                "chunk_id": chunk_id,
                "problems": issues
            })
        else:
            report["valid_chunks"] += 1

    report["strategy_distribution"] = dict(strategy_counts)
    report["chunk_type_distribution"] = dict(type_counts)

    return report


def main():

    print("Loading document chunks...")

    chunks = load_chunks()

    print(f"Total chunks loaded: {len(chunks)}")

    print("\nStarting data quality validation...")

    report = validate_chunks(chunks)

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n========== VALIDATION RESULTS ==========")

    print("Total chunks:", report["total_chunks"])
    print("Valid chunks:", report["valid_chunks"])
    print("Invalid chunks:", report["invalid_chunks"])

    print("Empty content:", report["empty_content"])
    print("Missing IDs:", report["missing_chunk_id"])
    print("Duplicate IDs:", len(report["duplicate_chunk_ids"]))
    print("Duplicate content:", report["duplicate_content"])
    print("Missing sources:", report["missing_source_file"])
    print("Invalid pages:", report["invalid_page_numbers"])
    print("Encoding warnings:", report["encoding_warnings"])

    print("\nStrategy distribution:")
    for name, count in report["strategy_distribution"].items():
        print(f"{name}: {count}")

    print("\nChunk type distribution:")
    for name, count in report["chunk_type_distribution"].items():
        print(f"{name}: {count}")

    print("\nValidation report saved to:")
    print(REPORT_FILE)


if __name__ == "__main__":
    main()

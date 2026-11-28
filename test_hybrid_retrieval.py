
from sentence_transformers import SentenceTransformer

from utils.retriever import (
    load_vector_database,
    retrieve_evidence,
)

from utils.evidence_processor import process_evidence
from utils.claim_parser import parse_claim


MODEL_NAME = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)

test_claims = [
    (
        "WPR Usual Status",
        "According to PLFS 2022-23, the Worker Population "
        "Ratio for persons aged 15 years and above in "
        "All India was 56.0% under Usual Status."
    ),
    (
        "UR Usual Status",
        "According to PLFS 2022-23, the Unemployment Rate "
        "for persons aged 15 years and above in "
        "All India was 3.2% under Usual Status."
    ),
    (
        "LFPR Usual Status",
        "According to PLFS 2022-23, the Labour Force "
        "Participation Rate for persons aged 15 years "
        "and above in All India was 57.9% under Usual Status."
    ),
    (
        "WPR CWS",
        "According to PLFS 2022-23, the Worker Population "
        "Ratio for persons aged 15 years and above in "
        "All India was 51.8% under Current Weekly Status."
    ),
]

print("Loading FAISS database...")

index, metadata = load_vector_database()

print("Indexed vectors:", index.ntotal)

print("\nLoading embedding model...")

model = SentenceTransformer(MODEL_NAME)

for test_name, claim in test_claims:

    print("\n" + "=" * 75)
    print("TEST:", test_name)
    print("=" * 75)

    claim_details = parse_claim(claim)

    print("Requested indicator:", claim_details.get("indicator"))
    print("Requested year:", claim_details.get("year"))
    print("Requested status:", claim_details.get("status"))

    results = retrieve_evidence(
        claim,
        model,
        index,
        metadata
    )

    processed = process_evidence(
        results,
        claim,
        claim_details=claim_details
    )

    print("\nTOP RANKED EVIDENCE")

    for rank, item in enumerate(processed[:5], start=1):

        print(f"\nRank: {rank}")
        print("Source:", item.get("source_file"))
        print("Page:", item.get("page_number"))
        print("Chunk ID:", item.get("chunk_id"))
        print("Evidence score:", item.get("evidence_score"))
        print("Indicators:", item.get("detected_indicators"))
        print("Years:", item.get("detected_years"))
        print("Reasons:", item.get("ranking_reasons"))
        print("Content:", item.get("content", "")[:500])

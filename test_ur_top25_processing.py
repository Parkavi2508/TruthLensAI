
from sentence_transformers import SentenceTransformer
from utils.retriever import MODEL_NAME, load_vector_database, retrieve_evidence
from utils.evidence_processor import process_evidence
from utils.claim_parser import parse_claim

claim = (
    "According to PLFS 2022-23, the unemployment rate (UR) "
    "for persons aged 15 years and above in All India under "
    "Usual Status was 3.2%."
)

expanded_query = (
    "PLFS 2022-23 unemployment rate for persons aged 15 years "
    "and above All India Usual Status. "
    "Table 32 major religious groups."
)

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

print("Loading FAISS database...")
index, metadata = load_vector_database()

print("\nRetrieving top 25 candidates...")
results = retrieve_evidence(
    expanded_query,
    model,
    index,
    metadata,
    top_k=25
)

print("Retrieved candidates:", len(results))

claim_details = parse_claim(claim)

print("\nProcessing evidence...")
processed = process_evidence(
    results,
    claim=claim,
    claim_details=claim_details
)

target_id = "kb2.pdf_p267_table1_1"

print("\n========== PROCESSED TOP 25 ==========")

target_rank = None

for rank, item in enumerate(processed, start=1):
    chunk_id = item.get("chunk_id", "")
    score = item.get("evidence_score", 0)

    print(
        f"\nRank: {rank}"
        f"\nChunk: {chunk_id}"
        f"\nSource: {item.get('source_file', '')}"
        f"\nPage: {item.get('page_number', '')}"
        f"\nRRF score: {item.get('rrf_score', '')}"
        f"\nEvidence score: {score}"
        f"\nReasons: {item.get('ranking_reasons', [])}"
    )

    if chunk_id == target_id:
        target_rank = rank

print("\n========== TARGET TABLE RESULT ==========")
print("Target:", target_id)
print("Processed rank:", target_rank if target_rank else "NOT FOUND")

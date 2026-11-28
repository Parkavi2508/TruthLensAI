
from sentence_transformers import SentenceTransformer

from utils.retriever import (
    load_vector_database,
    retrieve_evidence,
    MODEL_NAME,
)

QUERY = (
    "PLFS 2022-23 unemployment rate for persons aged "
    "15 years and above All India Usual Status. "
    "Table 32 major religious groups."
)

TARGET = "kb2.pdf_p267_table1_1"

print("Loading database...")
index, metadata = load_vector_database()

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

print("\nRunning actual production retrieval...")
results = retrieve_evidence(
    QUERY,
    model,
    index,
    metadata,
    top_k=20
)

print("\n========== PRODUCTION RETRIEVAL TOP 20 ==========")

target_found = False

for rank, item in enumerate(results, start=1):
    chunk_id = item.get("chunk_id")

    print(
        rank,
        chunk_id,
        "| Page:", item.get("page_number"),
        "| RRF:", round(item.get("rrf_score", 0), 6)
    )

    if chunk_id == TARGET:
        target_found = True
        print(">>> CORRECT UR TABLE FOUND AT RANK", rank)

print("\nTarget found:", target_found)

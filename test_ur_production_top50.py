
from sentence_transformers import SentenceTransformer
from utils.retriever import load_vector_database, retrieve_evidence, MODEL_NAME

QUERY = (
    "PLFS 2022-23 unemployment rate for persons aged "
    "15 years and above All India Usual Status. "
    "Table 32 major religious groups."
)

TARGET = "kb2.pdf_p267_table1_1"

index, metadata = load_vector_database()
model = SentenceTransformer(MODEL_NAME)

results = retrieve_evidence(
    QUERY, model, index, metadata, top_k=50
)

print("\n========== PRODUCTION RRF TOP 50 ==========")

target_found = False

for rank, item in enumerate(results, start=1):
    if item.get("chunk_id") == TARGET:
        target_found = True
        print("TARGET FOUND AT RANK:", rank)
        print("RRF SCORE:", item.get("rrf_score"))

    if rank <= 30:
        print(
            rank,
            item.get("chunk_id"),
            "| Page:", item.get("page_number"),
            "| RRF:", round(item.get("rrf_score", 0), 6)
        )

print("\nTarget found:", target_found)

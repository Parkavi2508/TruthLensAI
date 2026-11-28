
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

from utils.retriever import (
    load_vector_database,
    tokenize_text,
    MODEL_NAME,
)

TARGET = "kb2.pdf_p267_table1_1"

QUERY = (
    "PLFS 2022-23 unemployment rate for persons aged "
    "15 years and above All India Usual Status. "
    "Table 32 major religious groups."
)

print("Loading database...")
index, metadata = load_vector_database()

model = SentenceTransformer(MODEL_NAME)

embedding = model.encode(
    [QUERY],
    convert_to_numpy=True,
    normalize_embeddings=True
).astype("float32")

faiss_scores, faiss_indices = index.search(
    embedding,
    index.ntotal
)

corpus = [
    tokenize_text(item.get("content", ""))
    for item in metadata
]

bm25 = BM25Okapi(corpus)
bm25_scores = bm25.get_scores(tokenize_text(QUERY))

bm25_indices = sorted(
    range(len(metadata)),
    key=lambda i: bm25_scores[i],
    reverse=True
)

# Reciprocal Rank Fusion across the full corpus.
rrf_scores = {}

for rank, idx in enumerate(faiss_indices[0], start=1):
    idx = int(idx)
    rrf_scores[idx] = rrf_scores.get(idx, 0) + 1 / (60 + rank)

for rank, idx in enumerate(bm25_indices, start=1):
    rrf_scores[idx] = rrf_scores.get(idx, 0) + 1 / (60 + rank)

fused = sorted(
    rrf_scores.items(),
    key=lambda item: item[1],
    reverse=True
)

target_index = next(
    i for i, item in enumerate(metadata)
    if item.get("chunk_id") == TARGET
)

target_rank = next(
    rank for rank, (idx, score) in enumerate(fused, start=1)
    if idx == target_index
)

print("\n========== EXPANDED QUERY RRF ==========")
print("Target:", TARGET)
print("FAISS rank:", next(
    rank for rank, idx in enumerate(faiss_indices[0], start=1)
    if int(idx) == target_index
))
print("BM25 rank:", bm25_indices.index(target_index) + 1)
print("RRF rank:", target_rank)

print("\n========== TOP 15 FUSED RESULTS ==========")

for rank, (idx, score) in enumerate(fused[:15], start=1):
    item = metadata[idx]
    print(
        rank,
        item.get("chunk_id"),
        "| Page:", item.get("page_number"),
        "| RRF:", round(score, 6)
    )

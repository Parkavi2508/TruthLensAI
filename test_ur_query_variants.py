
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

from utils.retriever import load_vector_database, tokenize_text, MODEL_NAME

TARGET = "kb2.pdf_p267_table1_1"

queries = [
    "According to PLFS 2022-23, unemployment rate for persons aged 15 years and above in All India under Usual Status was 3.2%.",

    "PLFS 2022-23 unemployment rate UR usual status 15 years and above All India",

    "Table 32 unemployment rate usual status persons age 15 years and above 2022-23",

    "Unemployment Rate UR 15+ Rural Urban Rural+Urban Persons PLFS 2022-23",

    "PLFS 2022-23 major religious groups all India unemployment rate persons 15 years and above usual status"
]

print("Loading database...")
index, metadata = load_vector_database()

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

target_index = next(
    (i for i, item in enumerate(metadata)
     if item.get("chunk_id") == TARGET),
    None
)

if target_index is None:
    raise ValueError("Target chunk not found in metadata")

corpus = [
    tokenize_text(item.get("content", ""))
    for item in metadata
]

bm25 = BM25Okapi(corpus)

print("\n========== QUERY VARIANT RANKING ==========")

for number, query in enumerate(queries, start=1):
    embedding = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    scores, indices = index.search(embedding, index.ntotal)

    faiss_rank = next(
        (rank for rank, idx in enumerate(indices[0], start=1)
         if int(idx) == target_index),
        None
    )

    bm25_scores = bm25.get_scores(tokenize_text(query))

    bm25_ranking = sorted(
        range(len(metadata)),
        key=lambda i: bm25_scores[i],
        reverse=True
    )

    bm25_rank = bm25_ranking.index(target_index) + 1

    print(f"\nQuery {number}: {query}")
    print("FAISS rank:", faiss_rank)
    print("BM25 rank:", bm25_rank)
    print("FAISS similarity:",
          round(float(scores[0][faiss_rank - 1]), 5)
          if faiss_rank else None)
    print("BM25 score:", round(float(bm25_scores[target_index]), 5))

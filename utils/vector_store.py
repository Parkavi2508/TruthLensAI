
from pathlib import Path
import json
import numpy as np
import faiss


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"
VECTOR_FOLDER = PROJECT_ROOT / "data" / "vector_store"

EMBEDDING_FILE = PROCESSED_FOLDER / "chunk_embeddings.npz"
CHUNK_FILE = PROCESSED_FOLDER / "three_strategy_chunks.json"

INDEX_FILE = VECTOR_FOLDER / "faiss_index.bin"
METADATA_FILE = VECTOR_FOLDER / "index_metadata.json"


def load_data():

    if not EMBEDDING_FILE.exists():
        raise FileNotFoundError("Embedding file not found.")

    if not CHUNK_FILE.exists():
        raise FileNotFoundError("Chunk file not found.")

    embedding_data = np.load(EMBEDDING_FILE)

    embeddings = embedding_data["embeddings"].astype("float32")
    chunk_ids = embedding_data["chunk_ids"].tolist()

    with open(CHUNK_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    if isinstance(chunks, dict):
        chunks = chunks.get("chunks", [])

    if len(embeddings) != len(chunk_ids):
        raise ValueError("Embedding and chunk ID counts differ.")

    if len(chunk_ids) != len(chunks):
        raise ValueError(
            "Chunk count does not match embedding count. "
            "Regenerate embeddings from the current chunk file."
        )

    for index, chunk in enumerate(chunks):

        if chunk.get("chunk_id") != chunk_ids[index]:
            raise ValueError(
                f"Chunk order mismatch at position {index}."
            )

    return embeddings, chunks


def build_vector_store():

    print("Loading embeddings and document chunks...")

    embeddings, chunks = load_data()

    VECTOR_FOLDER.mkdir(parents=True, exist_ok=True)

    dimension = embeddings.shape[1]

    print("Total vectors:", len(embeddings))
    print("Vector dimensions:", dimension)

    # Inner product on normalized vectors gives cosine similarity.
    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    faiss.write_index(index, str(INDEX_FILE))

    metadata = []

    for chunk in chunks:

        metadata.append({
            "chunk_id": chunk.get("chunk_id"),
            "chunk_type": chunk.get("chunk_type"),
            "strategy": chunk.get("strategy"),
            "source_file": chunk.get("source_file"),
            "page_number": chunk.get("page_number"),
            "content": chunk.get("content")
        })

    with open(METADATA_FILE, "w", encoding="utf-8") as file:

        json.dump(
            metadata,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n========== VECTOR STORE RESULTS ==========")

    print("Vectors indexed:", index.ntotal)
    print("Dimensions:", dimension)
    print("Index type: IndexFlatIP")

    print("\nSaved files:")
    print(INDEX_FILE)
    print(METADATA_FILE)


if __name__ == "__main__":
    build_vector_store()

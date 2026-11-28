
from pathlib import Path
import json
import numpy as np

from sentence_transformers import SentenceTransformer


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"

INPUT_FILE = PROCESSED_FOLDER / "three_strategy_chunks.json"

OUTPUT_FILE = PROCESSED_FOLDER / "chunk_embeddings.npz"

MODEL_NAME = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)

BATCH_SIZE = 32


def load_chunks():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    if isinstance(chunks, dict):
        chunks = chunks.get("chunks", [])

    if not isinstance(chunks, list):
        raise ValueError("Invalid chunk JSON structure.")

    valid_chunks = [
        chunk for chunk in chunks
        if isinstance(chunk, dict)
        and isinstance(chunk.get("content"), str)
        and chunk["content"].strip()
        and chunk.get("chunk_id")
    ]

    return valid_chunks


def generate_embeddings():

    print("Loading document chunks...")

    chunks = load_chunks()

    print(f"Chunks loaded: {len(chunks)}")

    if not chunks:
        raise ValueError("No valid chunks available.")

    print("\nLoading multilingual embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    texts = [chunk["content"] for chunk in chunks]

    print("\nGenerating embeddings...")

    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    chunk_ids = np.array(
        [chunk["chunk_id"] for chunk in chunks]
    )

    np.savez_compressed(
        OUTPUT_FILE,
        embeddings=embeddings,
        chunk_ids=chunk_ids
    )

    print("\n========== EMBEDDING RESULTS ==========")

    print("Total embeddings:", len(embeddings))
    print("Embedding dimensions:", embeddings.shape[1])
    print("Embedding shape:", embeddings.shape)

    print("\nSaved to:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    generate_embeddings()

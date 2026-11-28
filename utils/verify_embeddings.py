
from pathlib import Path
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent

EMBEDDING_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "chunk_embeddings.npz"
)


def verify_embeddings():

    print("Loading embeddings...")

    if not EMBEDDING_FILE.exists():
        raise FileNotFoundError(
            f"Embedding file not found: {EMBEDDING_FILE}"
        )

    data = np.load(EMBEDDING_FILE)

    embeddings = data["embeddings"]
    chunk_ids = data["chunk_ids"]

    print("\n========== EMBEDDING VERIFICATION ==========")

    print("Total vectors:", len(embeddings))
    print("Vector dimensions:", embeddings.shape[1])
    print("Embedding shape:", embeddings.shape)
    print("Total chunk IDs:", len(chunk_ids))

    print("\nChecking vector validity...")

    print("Contains NaN:", np.isnan(embeddings).any())
    print("Contains Infinity:", np.isinf(embeddings).any())

    print(
        "All vectors normalized:",
        np.allclose(
            np.linalg.norm(embeddings, axis=1),
            1.0,
            atol=1e-4
        )
    )

    print("\nFirst 5 chunk IDs:")

    for chunk_id in chunk_ids[:5]:
        print(chunk_id)

    print("\nFirst embedding sample:")
    print(embeddings[0][:10])

    print("\nVerification completed!")


if __name__ == "__main__":
    verify_embeddings()

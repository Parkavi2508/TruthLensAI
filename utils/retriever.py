
from pathlib import Path
import json
import faiss
from rank_bm25 import BM25Okapi
import re

from utils.evidence_processor import process_evidence

from utils.statistical_verifier import (
    compare_claimed_value,
    extract_claimed_value,
    validate_claim_dimensions
)

from utils.cross_document_verifier import compare_documents
from utils.claim_parser import parse_claim

from sentence_transformers import SentenceTransformer


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

VECTOR_FOLDER = PROJECT_ROOT / "data" / "vector_store"

INDEX_FILE = VECTOR_FOLDER / "faiss_index.bin"
METADATA_FILE = VECTOR_FOLDER / "index_metadata.json"

MODEL_NAME = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)

TOP_K = 5

# ============================================================
# HYBRID RETRIEVAL CONFIGURATION
# ============================================================

BM25_TOP_K = 20
FAISS_TOP_K = 20
RRF_K = 60


# ============================================================
# TEXT TOKENIZATION FOR BM25
# ============================================================

def tokenize_text(text):

    text = str(text).lower()

    # Preserve meaningful statistical terms and numbers.
    tokens = re.findall(
        r"[a-z]+(?:-[a-z]+)*|\d{4}-\d{2}|\d+(?:\.\d+)?",
        text
    )

    return tokens


# ============================================================
# RECIPROCAL RANK FUSION
# ============================================================

def reciprocal_rank_fusion(
    faiss_results,
    bm25_results,
    rrf_k=RRF_K
):

    fused_scores = {}
    result_lookup = {}

    # FAISS ranking contribution.
    for rank, result in enumerate(faiss_results, start=1):

        chunk_id = result["chunk_id"]

        fused_scores[chunk_id] = (
            fused_scores.get(chunk_id, 0)
            + 1 / (rrf_k + rank)
        )

        result_lookup[chunk_id] = result

    # BM25 ranking contribution.
    for rank, result in enumerate(bm25_results, start=1):

        chunk_id = result["chunk_id"]

        fused_scores[chunk_id] = (
            fused_scores.get(chunk_id, 0)
            + 1 / (rrf_k + rank)
        )

        if chunk_id not in result_lookup:
            result_lookup[chunk_id] = result

    # Sort by combined RRF score.
    ranked_ids = sorted(
        fused_scores,
        key=lambda chunk_id: fused_scores[chunk_id],
        reverse=True
    )

    fused_results = []

    for chunk_id in ranked_ids:

        result = result_lookup[chunk_id].copy()

        result["rrf_score"] = fused_scores[chunk_id]

        fused_results.append(result)

    return fused_results



# ============================================================
# STEP 1: LOAD FAISS VECTOR DATABASE
# ============================================================

def load_vector_database():

    if not INDEX_FILE.exists():
        raise FileNotFoundError("FAISS index not found.")

    if not METADATA_FILE.exists():
        raise FileNotFoundError("Metadata file not found.")

    index = faiss.read_index(str(INDEX_FILE))

    with open(METADATA_FILE, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    if index.ntotal != len(metadata):
        raise ValueError(
            "FAISS index and metadata counts do not match."
        )

    return index, metadata



# ============================================================
# STEP 2: HYBRID EVIDENCE RETRIEVAL
# ============================================================

def retrieve_evidence(claim, model, index, metadata, top_k=TOP_K, bm25=None):

    if not isinstance(claim, str) or not claim.strip():
        raise ValueError("Please provide a valid claim.")

    # --------------------------------------------------------
    # A. FAISS SEMANTIC RETRIEVAL
    # --------------------------------------------------------

    query_embedding = model.encode(
        [claim],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    faiss_scores, faiss_indices = index.search(
        query_embedding,
        min(FAISS_TOP_K, index.ntotal)
    )

    faiss_results = []

    for score, idx in zip(faiss_scores[0], faiss_indices[0]):

        if idx < 0:
            continue

        chunk = metadata[int(idx)]

        result = chunk.copy()

        result["similarity_score"] = float(score)

        faiss_results.append(result)

    # --------------------------------------------------------
    # B. BM25 KEYWORD RETRIEVAL
    # --------------------------------------------------------

    if bm25 is None:
        tokenized_corpus = [
            tokenize_text(chunk.get("content", ""))
            for chunk in metadata
        ]

        bm25 = BM25Okapi(tokenized_corpus)

    query_tokens = tokenize_text(claim)

    bm25_scores = bm25.get_scores(query_tokens)

    top_bm25_indices = sorted(
        range(len(bm25_scores)),
        key=lambda i: bm25_scores[i],
        reverse=True
    )[:min(BM25_TOP_K, len(metadata))]

    bm25_results = []

    for idx in top_bm25_indices:

        chunk = metadata[idx]

        result = chunk.copy()

        result["similarity_score"] = 0.0
        result["bm25_score"] = float(bm25_scores[idx])

        bm25_results.append(result)

    # --------------------------------------------------------
    # C. COMBINE USING RECIPROCAL RANK FUSION
    # --------------------------------------------------------

    fused_results = reciprocal_rank_fusion(
        faiss_results,
        bm25_results
    )

    # --------------------------------------------------------
    # D. RETURN TOP HYBRID RESULTS
    # --------------------------------------------------------

    for result in fused_results:
        result["retrieval_method"] = "Hybrid FAISS + BM25 + RRF"

    return fused_results[:max(top_k, TOP_K)]

# ============================================================
# STEP 3: DISPLAY RANKED EVIDENCE
# ============================================================

def display_ranked_evidence(processed_results):

    print("\n========== RANKED EVIDENCE ==========")

    if not processed_results:
        print("No relevant evidence found.")
        return

    for number, result in enumerate(processed_results, start=1):

        print(f"\nEvidence {number}")

        print(
            "Similarity:",
            round(result.get("similarity_score", 0), 4)
        )

        print(
            "Evidence score:",
            result.get("evidence_score")
        )

        print("Source:", result.get("source_file"))
        print("Page:", result.get("page_number"))
        print("Chunk ID:", result.get("chunk_id"))

        print(
            "Indicators:",
            result.get("detected_indicators")
        )

        print(
            "Years:",
            result.get("detected_years")
        )

        print(
            "Ranking reasons:",
            result.get("ranking_reasons")
        )

        print("\nEvidence content:")
        print(result.get("content", "")[:1200])

        print("-" * 60)


# ============================================================
# STEP 4: STATISTICAL AND CROSS-DOCUMENT VERIFICATION
# ============================================================


def evaluate_claim_verification(claim, claim_details, comparison_fn=None):
    """Run the statistical and cross-document verification decision tree and return a structured dict."""

    requested_year = claim_details.get("year")
    requested_indicator = claim_details.get("indicator")
    requested_population = claim_details.get("population") or "Persons"
    requested_status = claim_details.get("status") or "Usual Status"
    requested_geography = claim_details.get("geography") or "All India"
    requested_age_group = claim_details.get("age_group") or "15 years and above"

    indicators = claim_details.get("indicators") or []

    requested_dimensions = {
        "indicator": requested_indicator,
        "year": requested_year,
        "geography": requested_geography,
        "age_group": requested_age_group,
        "population": requested_population,
        "status": requested_status,
    }

    base_result = {
        "verdict": "UNVERIFIABLE",
        "reason": None,
        "explanation": None,
        "claimed_value": claim_details.get("claimed_value"),
        "official_value": None,
        "difference": None,
        "requested_dimensions": requested_dimensions,
        "cross_document_agreement": None,
        "official_record": None,
        "dimension_validation": None,
        "comparison": None,
        "source_documents": [],
        "caveats": [],
    }

    # A single numerical value cannot safely verify multiple indicators.
    if len(indicators) > 1:
        reason = (
            "Multiple indicators were detected. "
            "Please provide one indicator per claim."
        )
        base_result["reason"] = reason
        base_result["explanation"] = reason
        return base_result

    if not requested_year:
        reason = "Survey year not detected."
        base_result["reason"] = reason
        base_result["explanation"] = reason
        return base_result

    if requested_indicator not in ("UR", "LFPR", "WPR"):
        reason = "A supported PLFS indicator was not detected."
        base_result["reason"] = reason
        base_result["explanation"] = reason
        return base_result

    compare_fn = comparison_fn or compare_documents

    comparison = compare_fn(
        requested_year=requested_year,
        requested_population=requested_population,
        requested_indicator=requested_indicator,
        requested_status=requested_status,
        requested_geography=requested_geography,
        requested_age_group=requested_age_group,
    )

    sources = comparison.get("sources", [])
    base_result["cross_document_agreement"] = comparison
    base_result["source_documents"] = sources

    # --------------------------------------------------------
    # CASE 1: NO EVIDENCE
    # --------------------------------------------------------

    if not sources:
        reason = comparison.get("message") or "No matching statistical evidence found."
        base_result["verdict"] = "INSUFFICIENT EVIDENCE"
        base_result["reason"] = reason
        base_result["explanation"] = reason
        return base_result

    # --------------------------------------------------------
    # CASE 2: CONFLICTING SOURCES
    # --------------------------------------------------------

    if comparison["status"] == "DISAGREEMENT":
        reason = "The available reports contain different statistical values."
        base_result["verdict"] = "CONFLICTING SOURCES"
        base_result["reason"] = reason
        base_result["explanation"] = reason
        return base_result

    # --------------------------------------------------------
    # CASE 3: AGREEMENT OR SINGLE SOURCE
    # --------------------------------------------------------

    if comparison["status"] not in ("AGREEMENT", "SINGLE_SOURCE"):
        reason = "Unexpected cross-document verification status."
        base_result["verdict"] = "UNVERIFIABLE"
        base_result["reason"] = reason
        base_result["explanation"] = reason
        return base_result

    # Use the first extracted statistical record.
    extracted = sources[0]
    base_result["official_record"] = extracted
    base_result["official_value"] = extracted.get("value")

    # --------------------------------------------------------
    # STEP 5: VALIDATE CLAIM DIMENSIONS
    # --------------------------------------------------------

    dimension_result = validate_claim_dimensions(
        claim_details,
        extracted
    )
    base_result["dimension_validation"] = dimension_result

    if not dimension_result["valid"]:
        reason = "Claim dimensions do not match the official evidence."
        base_result["verdict"] = "UNVERIFIABLE"
        base_result["reason"] = reason
        base_result["explanation"] = reason
        return base_result

    # --------------------------------------------------------
    # STEP 6: NUMERICAL VERIFICATION
    # --------------------------------------------------------

    claimed_value = claim_details.get("claimed_value")

    if claimed_value is None:
        claimed_value = extract_claimed_value(claim)

    base_result["claimed_value"] = claimed_value

    if claimed_value is None:
        official_val = extracted.get("value")
        indicator_name = extracted.get("indicator")
        year_str = extracted.get("year")
        pop_str = extracted.get("population") or extracted.get("gender") or "Persons"
        geo_str = extracted.get("geography") or "All India"
        reason = (
            f"No numerical percentage specified in claim. Official MoSPI {indicator_name} "
            f"for {year_str} ({pop_str}, {geo_str}) is {official_val}%."
        )
        base_result["verdict"] = "UNVERIFIABLE"
        base_result["reason"] = reason
        base_result["explanation"] = reason
        return base_result

    verification = compare_claimed_value(
        claimed_value,
        extracted["value"]
    )
    base_result["comparison"] = verification
    base_result["difference"] = verification.get("difference")
    base_result["explanation"] = verification.get("message")

    caveats = []
    if comparison["status"] == "SINGLE_SOURCE":
        caveats.append(
            "This result is based on one report. "
            "Independent cross-document confirmation is unavailable."
        )
        base_result["verdict"] = "SINGLE-SOURCE " + verification["status"]
    else:
        base_result["verdict"] = verification["status"]

    missing_sources = comparison.get("missing_sources") or []
    if missing_sources and comparison["status"] == "AGREEMENT":
        caveats.append(
            f"Not reported in: {', '.join(missing_sources)}."
        )

    if dimension_result.get("not_specified"):
        caveats.append(
            "Claim omitted dimensions defaulted or left unspecified: "
            + ", ".join(dimension_result["not_specified"])
            + "."
        )

    base_result["caveats"] = caveats
    return base_result


def verify_claim(claim, claim_details):

    result = evaluate_claim_verification(claim, claim_details)
    comparison = result["cross_document_agreement"]

    if comparison is None:
        print(f"\nFinal status: {result['verdict']}")
        print(f"Reason: {result['reason']}")
        return

    print("\n" + "=" * 60)
    print("CROSS-DOCUMENT STATISTICAL VERIFICATION")
    print("=" * 60)

    print("Cross-document status:", comparison["status"])
    print("Message:", comparison["message"])

    sources = comparison["sources"]

    for source in sources:

        print(
            source["source_file"],
            "->",
            source["value"],
            "%"
        )

    if not sources:
        print("\nFinal status: INSUFFICIENT EVIDENCE")
        return

    if comparison["status"] == "DISAGREEMENT":
        print("\nFinal status: CONFLICTING SOURCES")
        print(
            "Reason: The available reports contain "
            "different statistical values."
        )
        return

    if comparison["status"] not in ("AGREEMENT", "SINGLE_SOURCE"):
        print("\nFinal status: UNVERIFIABLE")
        print("Reason: Unexpected cross-document verification status.")
        return

    extracted = result["official_record"]

    print("\nOfficial statistical record:")
    print(extracted)

    dimension_result = result["dimension_validation"]

    print("\n" + "=" * 60)
    print("CLAIM DIMENSION VALIDATION")
    print("=" * 60)

    print("Dimensions valid:", dimension_result["valid"])

    print(
        "Matched dimensions:",
        dimension_result["matched_dimensions"]
    )

    print(
        "Unspecified dimensions:",
        dimension_result["not_specified"]
    )

    for mismatch in dimension_result["mismatches"]:
        print("Mismatch:", mismatch)

    if not dimension_result["valid"]:
        print("\nFinal status: UNVERIFIABLE")
        print(
            "Reason: Claim dimensions do not match "
            "the official evidence."
        )
        return

    verification = result["comparison"]

    if verification is None:
        print("\nFinal status: UNVERIFIABLE")
        print("Reason: No numerical percentage found.")
        return

    print("\n" + "=" * 60)
    print("CLAIM VERIFICATION RESULT")
    print("=" * 60)

    print("Claimed value:", verification["claimed_value"])
    print("Official value:", verification["official_value"])
    print("Difference:", verification["difference"])
    print("Status:", verification["status"])
    print("Explanation:", verification["message"])

    if comparison["status"] == "SINGLE_SOURCE":

        print(
            "\nFinal status: SINGLE-SOURCE "
            + verification["status"]
        )

        print(
            "Warning: This result is based on one report. "
            "Independent cross-document confirmation "
            "is unavailable."
        )

    else:

        print("\nFinal status:", verification["status"])

    print("\nSource:", extracted["source_file"])
    print("Page:", extracted["page_number"])
    print("Table:", extracted.get("table_number", "Not available"))


# ============================================================
# MAIN APPLICATION
# ============================================================

def main():

    # Load vector database.
    print("Loading FAISS vector database...")

    index, metadata = load_vector_database()

    print("Indexed vectors:", index.ntotal)

    # Load embedding model.
    print("\nLoading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    print("\n========== TRUTHLENS AI ==========")

    # Accept user claim.
    claim = input("\nEnter a statistical claim: ").strip()

    if not claim:

        print("Please enter a valid claim.")
        return

    # Step 1: Claim understanding.
    claim_details = parse_claim(claim)

    print("\n========== CLAIM UNDERSTANDING ==========")

    for key, value in claim_details.items():
        print(f"{key}: {value}")

    # Step 2: Evidence retrieval.
    results = retrieve_evidence(
        claim,
        model,
        index,
        metadata
    )

    # Step 3: Evidence processing and ranking.
    processed_results = process_evidence(
        results,
        claim,
        claim_details=claim_details
    )

    # Step 4: Statistical verification.
    verify_claim(
        claim,
        claim_details
    )

    # Step 5: Display retrieved evidence.
    display_ranked_evidence(processed_results)


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()

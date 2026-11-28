"""
Structured backend verification service for TruthLens AI.

Wraps the existing claim parser, hybrid FAISS + BM25 + RRF retriever,
metadata-aware evidence processor, cross-document comparison, and
statistical verification logic while caching models, indexes, BM25, and
structured evidence in memory.
"""

from datetime import datetime, timezone
import re
import threading
import uuid

from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from utils.claim_parser import parse_claim
from utils.evidence_processor import process_evidence
from utils.retriever import (
    MODEL_NAME,
    TOP_K,
    evaluate_claim_verification,
    load_vector_database,
    retrieve_evidence,
    tokenize_text,
)
from verify_unified_dataset import (
    compare_documents as compare_unified_documents,
    load_unified_dataset,
)


def _to_json_safe(value):
    """Recursively convert numpy or non-native scalars into JSON-safe Python values."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_to_json_safe(item) for item in value]
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            pass
    return str(value)


def _serialize_evidence_item(item):
    """Build a clean, JSON-serializable dictionary for one ranked evidence chunk."""
    return _to_json_safe(
        {
            "chunk_id": item.get("chunk_id"),
            "chunk_type": item.get("chunk_type"),
            "strategy": item.get("strategy"),
            "source_file": item.get("source_file"),
            "page_number": item.get("page_number"),
            "content": item.get("content", ""),
            "similarity_score": item.get("similarity_score"),
            "bm25_score": item.get("bm25_score"),
            "rrf_score": item.get("rrf_score"),
            "evidence_score": item.get("evidence_score"),
            "retrieval_method": item.get("retrieval_method"),
            "detected_indicators": item.get("detected_indicators", []),
            "detected_years": item.get("detected_years", []),
            "detected_geography": item.get("detected_geography"),
            "detected_geographies": item.get("detected_geographies", []),
            "detected_age_groups": item.get("detected_age_groups", []),
            "detected_populations": item.get("detected_populations", []),
            "detected_status": item.get("detected_status"),
            "detected_statuses": item.get("detected_statuses", []),
            "is_subgroup": bool(item.get("is_subgroup", False)),
            "ranking_reasons": item.get("ranking_reasons", []),
        }
    )


def _build_error_response(
    original_claim,
    error_code,
    error_message,
    verification_id=None,
):
    """Construct a structured, JSON-serializable error response without crashing."""
    return {
        "ok": False,
        "verification_id": verification_id or str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "original_claim": original_claim if isinstance(original_claim, str) else "",
        "verdict": "UNVERIFIABLE" if error_code in ("EMPTY_CLAIM", "INVALID_CLAIM") else "ERROR",
        "claimed_value": None,
        "official_value": None,
        "indicator": None,
        "survey_year": None,
        "geography": None,
        "age_group": None,
        "population": None,
        "statistical_status": None,
        "explanation": error_message,
        "comparison": None,
        "dimension_validation": None,
        "cross_document_agreement": None,
        "matched_evidence": [],
        "source_documents": [],
        "confidence": None,
        "caveats": [error_message],
        "parsed_claim": None,
        "error": error_message,
        "error_code": error_code,
    }


def _validate_claim_input(claim):
    """Validate incoming claim input before invoking retrieval/verification."""
    if not isinstance(claim, str):
        return False, "INVALID_CLAIM", "Claim must be a non-empty text string."

    stripped = claim.strip()
    if not stripped:
        return False, "EMPTY_CLAIM", "Please provide a statistical claim to verify."

    if not re.search(r"[a-zA-Z0-9]", stripped):
        return (
            False,
            "INVALID_CLAIM",
            "Claim must contain alphanumeric text.",
        )

    return True, None, stripped


class VerificationService:
    """Thread-safe, cached backend verification service for TruthLens AI."""

    def __init__(
        self,
        model_loader=None,
        vector_db_loader=None,
        unified_dataset_loader=None,
    ):
        self._lock = threading.Lock()
        self._model_loader = model_loader or (lambda: SentenceTransformer(MODEL_NAME))
        self._vector_db_loader = vector_db_loader or load_vector_database
        self._unified_dataset_loader = unified_dataset_loader or load_unified_dataset

        self._model = None
        self._index = None
        self._metadata = None
        self._bm25 = None
        self._unified_records = None

    def _ensure_vector_and_bm25_loaded(self):
        """Load FAISS index, chunk metadata, and pre-built BM25 index once."""
        if self._index is not None and self._metadata is not None and self._bm25 is not None:
            return
        with self._lock:
            if self._index is None or self._metadata is None:
                index, metadata = self._vector_db_loader()
                tokenized_corpus = [
                    tokenize_text(chunk.get("content", ""))
                    for chunk in metadata
                ]
                bm25 = BM25Okapi(tokenized_corpus)
                self._index = index
                self._metadata = metadata
                self._bm25 = bm25

    def _ensure_model_loaded(self):
        """Load SentenceTransformer embedding model once."""
        if self._model is not None:
            return
        with self._lock:
            if self._model is None:
                self._model = self._model_loader()

    def _ensure_unified_records_loaded(self):
        """Load unified statistical evidence records once."""
        if self._unified_records is not None:
            return
        with self._lock:
            if self._unified_records is None:
                self._unified_records = self._unified_dataset_loader()

    def _compare_cached_documents(
        self,
        requested_year,
        requested_population="Persons",
        requested_indicator="UR",
        requested_status="Usual Status",
        requested_geography="All India",
        requested_age_group="15 years and above",
    ):
        """Run cross-document comparison using the cached unified evidence records."""
        return compare_unified_documents(
            records=self._unified_records,
            year=requested_year,
            indicator=requested_indicator,
            status=requested_status,
            geography=requested_geography,
            population=requested_population,
            age_group=requested_age_group or "15 years and above",
        )

    def get_resources_status(self):
        """Return current cache state without triggering heavy model loads."""
        return {
            "model_loaded": self._model is not None,
            "faiss_loaded": self._index is not None,
            "metadata_loaded": self._metadata is not None,
            "bm25_loaded": self._bm25 is not None,
            "unified_dataset_loaded": self._unified_records is not None,
            "indexed_vectors": int(self._index.ntotal) if self._index is not None else None,
            "metadata_chunks": len(self._metadata) if self._metadata is not None else None,
            "unified_records_count": (
                len(self._unified_records) if self._unified_records is not None else None
            ),
        }

    def verify(self, claim, top_k=TOP_K):
        """
        Execute the full TruthLens AI verification pipeline for a claim and
        return a structured, JSON-serializable response dictionary.
        """
        verification_id = str(uuid.uuid4())

        is_valid, error_code, validated_or_msg = _validate_claim_input(claim)
        if not is_valid:
            return _build_error_response(
                original_claim=claim,
                error_code=error_code,
                error_message=validated_or_msg,
                verification_id=verification_id,
            )

        cleaned_claim = validated_or_msg

        # Load cached vector database + BM25 corpus.
        try:
            self._ensure_vector_and_bm25_loaded()
        except FileNotFoundError as exc:
            return _build_error_response(
                original_claim=cleaned_claim,
                error_code="MISSING_INDEX",
                error_message=f"Vector database file missing: {exc}",
                verification_id=verification_id,
            )
        except Exception as exc:
            return _build_error_response(
                original_claim=cleaned_claim,
                error_code="INDEX_LOAD_ERROR",
                error_message=f"Failed to load vector database: {exc}",
                verification_id=verification_id,
            )

        # Load cached embedding model.
        try:
            self._ensure_model_loaded()
        except Exception as exc:
            return _build_error_response(
                original_claim=cleaned_claim,
                error_code="MODEL_LOAD_ERROR",
                error_message=f"Failed to load embedding model: {exc}",
                verification_id=verification_id,
            )

        # Load cached unified statistical evidence dataset.
        try:
            self._ensure_unified_records_loaded()
        except FileNotFoundError as exc:
            return _build_error_response(
                original_claim=cleaned_claim,
                error_code="MISSING_UNIFIED_DATASET",
                error_message=f"Unified statistical dataset missing: {exc}",
                verification_id=verification_id,
            )
        except Exception as exc:
            return _build_error_response(
                original_claim=cleaned_claim,
                error_code="DATASET_LOAD_ERROR",
                error_message=f"Failed to load unified statistical dataset: {exc}",
                verification_id=verification_id,
            )

        # Step 1: Parse claim dimensions.
        claim_details = parse_claim(cleaned_claim)

        # Step 2 & 3: Hybrid FAISS + BM25 + RRF retrieval and metadata-aware processing.
        try:
            raw_results = retrieve_evidence(
                cleaned_claim,
                self._model,
                self._index,
                self._metadata,
                top_k=top_k,
                bm25=self._bm25,
            )
            processed_results = process_evidence(
                raw_results,
                cleaned_claim,
                claim_details=claim_details,
            )
        except Exception as exc:
            return _build_error_response(
                original_claim=cleaned_claim,
                error_code="RETRIEVAL_ERROR",
                error_message=f"Evidence retrieval failed: {exc}",
                verification_id=verification_id,
            )

        # Step 4: Statistical and cross-document verification via existing logic.
        decision = evaluate_claim_verification(
            cleaned_claim,
            claim_details,
            comparison_fn=self._compare_cached_documents,
        )

        requested_dims = decision.get("requested_dimensions") or {}
        official_record = decision.get("official_record") or {}

        serialized_evidence = [
            _serialize_evidence_item(item) for item in processed_results
        ]

        response = {
            "ok": True,
            "verification_id": verification_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "original_claim": cleaned_claim,
            "verdict": decision["verdict"],
            "claimed_value": decision.get("claimed_value"),
            "official_value": decision.get("official_value"),
            "indicator": official_record.get("indicator") or requested_dims.get("indicator"),
            "survey_year": official_record.get("year") or requested_dims.get("year"),
            "geography": official_record.get("geography") or requested_dims.get("geography"),
            "age_group": official_record.get("age_group") or requested_dims.get("age_group"),
            "population": official_record.get("population") or requested_dims.get("population"),
            "statistical_status": official_record.get("status") or requested_dims.get("status"),
            "explanation": decision.get("explanation") or decision.get("reason") or "",
            "comparison": decision.get("comparison"),
            "dimension_validation": decision.get("dimension_validation"),
            "cross_document_agreement": decision.get("cross_document_agreement"),
            "matched_evidence": serialized_evidence,
            "source_documents": decision.get("source_documents") or [],
            # Existing engine does not compute a calibrated verdict confidence score.
            "confidence": None,
            "caveats": decision.get("caveats") or [],
            "parsed_claim": claim_details,
            "error": None,
            "error_code": None,
        }

        return _to_json_safe(response)


_default_service_lock = threading.Lock()
_default_service = None


def get_verification_service():
    """Return the process-wide cached VerificationService singleton."""
    global _default_service
    if _default_service is None:
        with _default_service_lock:
            if _default_service is None:
                _default_service = VerificationService()
    return _default_service


def verify_claim_structured(claim, top_k=TOP_K):
    """Verify a claim using the shared cached VerificationService."""
    return get_verification_service().verify(claim, top_k=top_k)

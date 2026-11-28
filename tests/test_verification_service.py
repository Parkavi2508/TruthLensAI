"""
Focused tests for utils.verification_service using the real TruthLens AI
verification pipeline and error-handling edge cases.
"""

import contextlib
import io
import json
import pytest

from utils.claim_parser import parse_claim
from utils.retriever import verify_claim
from utils.verification_service import (
    VerificationService,
    get_verification_service,
)


@pytest.fixture(scope="module")
def service():
    """Share a single cached VerificationService across real pipeline tests."""
    return get_verification_service()


def test_real_match_wpr_rural_cws_2022_23(service):
    claim = (
        "According to PLFS 2022-23, the Worker Population Ratio for rural "
        "persons aged 15 years and above under Current Weekly Status was 54.2%."
    )
    result = service.verify(claim)

    assert result["ok"] is True
    assert result["verdict"] == "MATCH"
    assert result["claimed_value"] == 54.2
    assert result["official_value"] == 54.2
    assert result["indicator"] == "WPR"
    assert result["survey_year"] == "2022-23"
    assert result["geography"] == "Rural"
    assert result["statistical_status"] == "CWS"
    assert result["comparison"]["status"] == "MATCH"
    assert result["comparison"]["difference"] == 0.0
    assert result["dimension_validation"]["valid"] is True
    assert result["cross_document_agreement"]["status"] == "AGREEMENT"
    assert result["confidence"] is None
    assert len(result["source_documents"]) == 3
    assert len(result["matched_evidence"]) > 0

    for item in result["matched_evidence"]:
        assert item["source_file"]
        assert item["page_number"] is not None

    # Verify strict JSON serializability.
    encoded = json.dumps(result)
    assert isinstance(encoded, str)


def test_real_mismatch_wrong_value_55_2(service):
    claim = (
        "According to PLFS 2022-23, the Worker Population Ratio for rural "
        "persons aged 15 years and above under Current Weekly Status was 55.2%."
    )
    result = service.verify(claim)

    assert result["ok"] is True
    assert result["verdict"] == "MISMATCH"
    assert result["claimed_value"] == 55.2
    assert result["official_value"] == 54.2
    assert result["comparison"]["status"] == "MISMATCH"
    assert result["comparison"]["difference"] == 1.0
    assert len(result["source_documents"]) == 3
    assert len(result["matched_evidence"]) > 0
    json.dumps(result)


def test_real_mismatch_wrong_year_2021_22(service):
    claim = (
        "According to PLFS 2021-22, the Worker Population Ratio for rural "
        "persons aged 15 years and above under Current Weekly Status was 54.2%."
    )
    result = service.verify(claim)

    assert result["ok"] is True
    assert result["verdict"] == "MISMATCH"
    assert result["claimed_value"] == 54.2
    assert result["official_value"] == 49.9
    assert result["survey_year"] == "2021-22"
    assert result["comparison"]["status"] == "MISMATCH"
    json.dumps(result)


def test_real_mismatch_wrong_geography_urban(service):
    claim = (
        "According to PLFS 2022-23, the Worker Population Ratio for urban "
        "persons aged 15 years and above under Current Weekly Status was 54.2%."
    )
    result = service.verify(claim)

    assert result["ok"] is True
    assert result["verdict"] == "MISMATCH"
    assert result["claimed_value"] == 54.2
    assert result["official_value"] == 46.0
    assert result["geography"] == "Urban"
    assert result["comparison"]["status"] == "MISMATCH"
    json.dumps(result)


def test_real_insufficient_evidence_unindexed_year(service):
    claim = (
        "According to PLFS 2024-25, the Worker Population Ratio for persons "
        "aged 15 years and above in All India was 56.0% under Usual Status."
    )
    result = service.verify(claim)

    assert result["ok"] is True
    assert result["verdict"] == "INSUFFICIENT EVIDENCE"
    assert result["official_value"] is None
    assert result["source_documents"] == []
    assert result["cross_document_agreement"]["status"] == "NO_EVIDENCE"
    assert len(result["matched_evidence"]) > 0
    for item in result["matched_evidence"]:
        assert item["source_file"]
        assert item["page_number"] is not None
    json.dumps(result)


def test_caching_reuses_model_index_bm25_and_records(service):
    status = service.get_resources_status()
    assert status["model_loaded"] is True
    assert status["faiss_loaded"] is True
    assert status["metadata_loaded"] is True
    assert status["bm25_loaded"] is True
    assert status["unified_dataset_loaded"] is True
    assert status["indexed_vectors"] == 6438
    assert status["metadata_chunks"] == 6438
    assert status["unified_records_count"] == 1080


def test_error_handling_empty_and_invalid_claims():
    isolated = VerificationService(
        model_loader=lambda: (_ for _ in ()).throw(AssertionError("Should not load model")),
        vector_db_loader=lambda: (_ for _ in ()).throw(AssertionError("Should not load index")),
        unified_dataset_loader=lambda: (_ for _ in ()).throw(AssertionError("Should not load dataset")),
    )

    empty_res = isolated.verify("   ")
    assert empty_res["ok"] is False
    assert empty_res["error_code"] == "EMPTY_CLAIM"
    assert empty_res["verdict"] == "UNVERIFIABLE"
    assert empty_res["matched_evidence"] == []
    json.dumps(empty_res)

    non_str_res = isolated.verify(None)
    assert non_str_res["ok"] is False
    assert non_str_res["error_code"] == "INVALID_CLAIM"
    json.dumps(non_str_res)

    punct_res = isolated.verify("???!!!")
    assert punct_res["ok"] is False
    assert punct_res["error_code"] == "INVALID_CLAIM"
    json.dumps(punct_res)


def test_error_handling_missing_index_model_and_retrieval_failures():
    missing_idx_service = VerificationService(
        vector_db_loader=lambda: (_ for _ in ()).throw(FileNotFoundError("FAISS index not found.")),
    )
    res1 = missing_idx_service.verify("Test claim 2022-23 WPR 54.2%")
    assert res1["ok"] is False
    assert res1["error_code"] == "MISSING_INDEX"
    assert res1["verdict"] == "ERROR"
    json.dumps(res1)

    model_err_service = VerificationService(
        vector_db_loader=lambda: (object(), [{"chunk_id": "1", "content": "sample"}]),
        model_loader=lambda: (_ for _ in ()).throw(RuntimeError("Model failed")),
    )
    res2 = model_err_service.verify("Test claim 2022-23 WPR 54.2%")
    assert res2["ok"] is False
    assert res2["error_code"] == "MODEL_LOAD_ERROR"
    assert res2["verdict"] == "ERROR"
    json.dumps(res2)

    class BrokenModel:
        def encode(self, *args, **kwargs):
            raise RuntimeError("Encoding failed")

    retrieval_err_service = VerificationService(
        vector_db_loader=lambda: (object(), [{"chunk_id": "1", "content": "sample"}]),
        model_loader=lambda: BrokenModel(),
        unified_dataset_loader=lambda: [],
    )
    res3 = retrieval_err_service.verify("Test claim 2022-23 WPR 54.2%")
    assert res3["ok"] is False
    assert res3["error_code"] == "RETRIEVAL_ERROR"
    assert res3["verdict"] == "ERROR"
    json.dumps(res3)


def test_cli_verify_claim_output_preserved():
    claim = (
        "According to PLFS 2022-23, the Worker Population Ratio for rural "
        "persons aged 15 years and above under Current Weekly Status was 54.2%."
    )
    claim_details = parse_claim(claim)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ret = verify_claim(claim, claim_details)

    output = buf.getvalue()
    assert ret is None
    assert "Final status: MATCH" in output
    assert "Claimed value: 54.2" in output
    assert "Official value: 54.2" in output
    assert "Source: kb1.pdf" in output

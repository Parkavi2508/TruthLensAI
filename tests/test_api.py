"""
Automated Flask API tests for TruthLens AI using a temporary SQLite database.
"""

import pytest

from app import MAX_EVIDENCE_LIMIT, create_app
from utils.history_store import HistoryStore


@pytest.fixture
def api_app(tmp_path):
    """Create an isolated Flask app backed by a temporary SQLite history DB."""
    db_file = tmp_path / "test_history.db"
    app = create_app(
        {
            "TESTING": True,
            "HISTORY_DB_PATH": str(db_file),
        }
    )
    return app


@pytest.fixture
def client(api_app):
    return api_app.test_client()


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ok"] is True
    assert data["status"] == "healthy"
    assert data["history_db"] == "connected"
    assert "resources" in data


def test_dashboard_initial_zero_verifications_and_real_corpus(client):
    resp = client.get("/api/dashboard")
    assert resp.status_code == 200
    data = resp.get_json()

    assert data["ok"] is True
    corpus = data["corpus"]
    assert corpus["source_reports_count"] == 3
    assert corpus["source_reports"] == ["kb1.pdf", "kb2.pdf", "kb3.pdf"]
    assert corpus["indexed_chunks_count"] == 6438
    assert corpus["structured_evidence_count"] == 1080
    assert "2022-23" in corpus["available_years"]
    assert corpus["available_indicators"] == ["LFPR", "UR", "WPR"]
    assert isinstance(corpus["evidence_by_year"], dict)
    assert sum(corpus["evidence_by_year"].values()) == corpus["structured_evidence_count"]
    assert len(corpus["source_reports_summary"]) == 3
    assert corpus["source_reports_summary"][0]["filename"] == "kb1.pdf"
    assert "indexed_chunks_count" in corpus["source_reports_summary"][0]
    assert "structured_records_count" in corpus["source_reports_summary"][0]

    verifications = data["verifications"]
    assert verifications["total_verified"] == 0
    assert verifications["match_count"] == 0
    assert verifications["mismatch_count"] == 0
    assert verifications["inconclusive_count"] == 0
    assert verifications["recent_verifications"] == []
    assert verifications["activity_timeline"] == []


def test_example_claims_endpoint(client):
    resp = client.get("/api/claims/examples")
    assert resp.status_code == 200
    data = resp.get_json()

    assert data["ok"] is True
    assert data["total"] == 20
    assert len(data["claims"]) == 20
    assert data["claims"][0]["claim_id"] == "C01"


def test_verify_empty_and_malformed_requests(client):
    # Non-JSON body
    r1 = client.post("/api/verify", data="not json", content_type="text/plain")
    assert r1.status_code == 400
    assert r1.get_json()["ok"] is False

    # Missing 'claim' field
    r2 = client.post("/api/verify", json={"text": "hello"})
    assert r2.status_code == 400
    assert r2.get_json()["error_code"] == "MISSING_CLAIM"

    # Empty whitespace claim
    r3 = client.post("/api/verify", json={"claim": "   "})
    assert r3.status_code == 400
    assert r3.get_json()["error_code"] == "EMPTY_CLAIM"

    # Punctuation-only invalid claim
    r4 = client.post("/api/verify", json={"claim": "???"})
    assert r4.status_code == 400
    assert r4.get_json()["error_code"] == "INVALID_CLAIM"

    # Invalid top_k
    r5 = client.post("/api/verify", json={"claim": "WPR 54.2%", "top_k": 999})
    assert r5.status_code == 400
    assert r5.get_json()["error_code"] == "INVALID_TOP_K"

    # None of these failed requests should be stored in history
    hist = client.get("/api/history").get_json()
    assert hist["total"] == 0


def test_verify_internal_error_returns_500_and_not_saved(client, monkeypatch):
    def fake_verify_fail(claim, top_k=5):
        return {
            "ok": False,
            "verification_id": "err-1",
            "timestamp": "2026-11-26T00:00:00+00:00",
            "original_claim": claim,
            "verdict": "ERROR",
            "error": "Simulated index failure",
            "error_code": "MISSING_INDEX",
        }

    monkeypatch.setattr("app.verify_claim_structured", fake_verify_fail)
    resp = client.post("/api/verify", json={"claim": "According to PLFS 2022-23, WPR was 54.2%."})
    assert resp.status_code == 500
    data = resp.get_json()
    assert data["ok"] is False
    assert data["error_code"] == "MISSING_INDEX"

    # Must not save internal failures in history
    hist = client.get("/api/history").get_json()
    assert hist["total"] == 0


def test_verify_match_mismatch_insufficient_and_history_flow(client):
    # 1. MATCH claim
    match_claim = (
        "According to PLFS 2022-23, the Worker Population Ratio for rural "
        "persons aged 15 years and above under Current Weekly Status was 54.2%."
    )
    r_match = client.post("/api/verify", json={"claim": match_claim})
    assert r_match.status_code == 200
    d_match = r_match.get_json()
    assert d_match["ok"] is True
    assert d_match["verdict"] == "MATCH"
    assert d_match["claimed_value"] == 54.2
    assert d_match["official_value"] == 54.2
    match_id = d_match["verification_id"]

    # 2. MISMATCH claim
    mismatch_claim = (
        "According to PLFS 2022-23, the Worker Population Ratio for rural "
        "persons aged 15 years and above under Current Weekly Status was 55.2%."
    )
    r_mismatch = client.post("/api/verify", json={"claim": mismatch_claim})
    assert r_mismatch.status_code == 200
    d_mismatch = r_mismatch.get_json()
    assert d_mismatch["ok"] is True
    assert d_mismatch["verdict"] == "MISMATCH"
    assert d_mismatch["claimed_value"] == 55.2
    assert d_mismatch["official_value"] == 54.2

    # 3. INSUFFICIENT EVIDENCE claim (still HTTP 200 and recorded in history)
    insuff_claim = (
        "According to PLFS 2024-25, the Worker Population Ratio for persons "
        "aged 15 years and above in All India was 56.0% under Usual Status."
    )
    r_insuff = client.post("/api/verify", json={"claim": insuff_claim})
    assert r_insuff.status_code == 200
    d_insuff = r_insuff.get_json()
    assert d_insuff["ok"] is True
    assert d_insuff["verdict"] == "INSUFFICIENT EVIDENCE"

    # 4. History list & detail retrieval
    r_hist = client.get("/api/history")
    assert r_hist.status_code == 200
    d_hist = r_hist.get_json()
    assert d_hist["total"] == 3
    assert len(d_hist["items"]) == 3

    r_detail = client.get(f"/api/history/{match_id}")
    assert r_detail.status_code == 200
    d_detail = r_detail.get_json()
    assert d_detail["ok"] is True
    assert d_detail["verification"]["verification_id"] == match_id
    assert d_detail["verification"]["verdict"] == "MATCH"

    r_missing = client.get("/api/history/non-existent-id")
    assert r_missing.status_code == 404

    # 5. Dashboard now reflects the 3 real verification executions
    dash = client.get("/api/dashboard").get_json()
    assert dash["verifications"]["total_verified"] == 3
    assert dash["verifications"]["match_count"] == 1
    assert dash["verifications"]["mismatch_count"] == 1
    assert dash["verifications"]["inconclusive_count"] == 1
    assert len(dash["verifications"]["activity_timeline"]) >= 1
    assert sum(item["count"] for item in dash["verifications"]["activity_timeline"]) == 3


def test_history_store_prevents_duplicate_verification_id(tmp_path):
    store = HistoryStore(db_path=tmp_path / "dup.db")
    sample = {
        "ok": True,
        "verification_id": "same-id-123",
        "timestamp": "2026-11-26T00:00:00+00:00",
        "original_claim": "Sample claim",
        "verdict": "MATCH",
        "claimed_value": 54.2,
        "official_value": 54.2,
        "indicator": "WPR",
        "survey_year": "2022-23",
    }

    assert store.save_verification(sample) is True
    assert store.save_verification(sample) is False
    assert store.list_verifications()["total"] == 1


def test_evidence_filters_and_pagination(client):
    # Filter by year, indicator, and source_file
    resp = client.get("/api/evidence?year=2022-23&indicator=WPR&source_file=kb1.pdf")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ok"] is True
    assert data["total"] == 18  # 2 statuses * 3 geographies * 3 genders
    assert len(data["records"]) == 18
    for rec in data["records"]:
        assert rec["year"] == "2022-23"
        assert rec["indicator"] == "WPR"
        assert rec["source_file"] == "kb1.pdf"

    # Pagination & max limit enforcement
    r_page = client.get("/api/evidence?limit=5&offset=10")
    assert r_page.status_code == 200
    d_page = r_page.get_json()
    assert d_page["total"] == 1080
    assert d_page["limit"] == 5
    assert d_page["offset"] == 10
    assert len(d_page["records"]) == 5

    r_over = client.get(f"/api/evidence?limit={MAX_EVIDENCE_LIMIT + 500}")
    assert r_over.status_code == 200
    d_over = r_over.get_json()
    assert d_over["limit"] == MAX_EVIDENCE_LIMIT
    assert len(d_over["records"]) == MAX_EVIDENCE_LIMIT

    r_bad_limit = client.get("/api/evidence?limit=0")
    assert r_bad_limit.status_code == 400


def test_reports_listing_and_secure_pdf_serving(client):
    r_list = client.get("/api/reports")
    assert r_list.status_code == 200
    d_list = r_list.get_json()
    assert d_list["ok"] is True
    assert d_list["total"] == 3
    filenames = [r["filename"] for r in d_list["reports"]]
    assert filenames == ["kb1.pdf", "kb2.pdf", "kb3.pdf"]

    # Valid PDF retrieval
    r_pdf = client.get("/api/reports/kb1.pdf/pdf")
    assert r_pdf.status_code == 200
    assert r_pdf.mimetype == "application/pdf"
    assert r_pdf.data.startswith(b"%PDF-")

    # Unknown filename
    assert client.get("/api/reports/kb99.pdf/pdf").status_code == 404

    # Path traversal, nested paths, and encoded traversal rejections
    assert client.get("/api/reports/../../app.py/pdf").status_code in (400, 404)
    assert client.get("/api/reports/..%2F..%2Fapp.py/pdf").status_code in (400, 404)
    assert client.get("/api/reports/sub/kb1.pdf/pdf").status_code in (400, 404)
    assert client.get("/api/reports/..\\..\\AGENTS.md/pdf").status_code in (400, 404)


def test_verify_idempotency_and_repeated_claims(client):
    claim = (
        "According to PLFS 2022-23, the Worker Population Ratio for rural "
        "persons aged 15 years and above under Current Weekly Status was 54.2%."
    )

    # 1. Submitting the same claim twice without request_id creates two separate history entries
    r1 = client.post("/api/verify", json={"claim": claim})
    assert r1.status_code == 200
    id1 = r1.get_json()["verification_id"]

    r2 = client.post("/api/verify", json={"claim": claim})
    assert r2.status_code == 200
    id2 = r2.get_json()["verification_id"]

    assert id1 != id2

    # Check history count reflects both distinct submissions
    h1 = client.get("/api/history").get_json()
    assert h1["total"] == 2

    # 2. Submitting with request_id protects against network retries
    retry_id = "test-network-retry-id-12345"
    r3 = client.post("/api/verify", json={"claim": claim, "request_id": retry_id})
    assert r3.status_code == 200
    d3 = r3.get_json()
    assert d3["verification_id"] == retry_id

    # Second call with the same request_id returns existing record without duplicating
    r4 = client.post("/api/verify", json={"claim": claim, "request_id": retry_id})
    assert r4.status_code == 200
    d4 = r4.get_json()
    assert d4["verification_id"] == retry_id

    h2 = client.get("/api/history").get_json()
    assert h2["total"] == 3

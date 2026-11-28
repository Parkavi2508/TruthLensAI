"""
Flask backend API for TruthLens AI.

Exposes structured statistical claim verification, corpus dashboard metrics,
evidence exploration, sample claims, official PLFS PDF report serving, and
SQLite-backed verification history while preserving the existing AI engine.
"""

from functools import lru_cache
import json
import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import pymupdf

from utils.history_store import DEFAULT_HISTORY_DB_PATH, HistoryStore
from utils.retriever import TOP_K
from utils.verification_service import (
    get_verification_service,
    verify_claim_structured,
)


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_REPORTS_DIR = DATA_DIR / "raw_reports"
CLAIMS_FILE = DATA_DIR / "claims" / "truthlens_sample_claims.json"
UNIFIED_EVIDENCE_FILE = DATA_DIR / "processed" / "unified_statistical_evidence.json"
INDEX_METADATA_FILE = DATA_DIR / "vector_store" / "index_metadata.json"

ALLOWED_REPORT_FILES = ("kb1.pdf", "kb2.pdf", "kb3.pdf")

REPORT_DESCRIPTIONS = {
    "kb1.pdf": {
        "title": "Periodic Labour Force Survey (PLFS) — Annual Report [July, 2023 – June, 2024] (PIB Summary)",
        "document_type": "Official Press Release / Summary Tables",
        "publisher": "Ministry of Statistics and Programme Implementation (MoSPI) / PIB",
    },
    "kb2.pdf": {
        "title": "Annual Report, Periodic Labour Force Survey (PLFS), July 2022 – June 2023",
        "document_type": "Official PLFS Annual Report",
        "publisher": "Ministry of Statistics and Programme Implementation (MoSPI), NSO",
    },
    "kb3.pdf": {
        "title": "Annual Report, Periodic Labour Force Survey (PLFS), July 2023 – June 2024",
        "document_type": "Official PLFS Annual Report",
        "publisher": "Ministry of Statistics and Programme Implementation (MoSPI), NSO",
    },
}

DEFAULT_EVIDENCE_LIMIT = 50
MAX_EVIDENCE_LIMIT = 200
DEFAULT_HISTORY_LIMIT = 50
MAX_HISTORY_LIMIT = 200


@lru_cache(maxsize=1)
def _load_unified_evidence():
    with UNIFIED_EVIDENCE_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _load_index_metadata():
    with INDEX_METADATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _load_sample_claims():
    with CLAIMS_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _build_reports_catalog():
    """Build report metadata strictly from existing PDFs and processed files."""
    unified = _load_unified_evidence()
    chunks = _load_index_metadata()

    reports = []
    for filename in ALLOWED_REPORT_FILES:
        pdf_path = RAW_REPORTS_DIR / filename
        if not pdf_path.is_file():
            continue

        with pymupdf.open(pdf_path) as doc:
            page_count = len(doc)

        file_chunks = [c for c in chunks if c.get("source_file") == filename]
        file_records = [r for r in unified if r.get("source_file") == filename]
        years = sorted({r["year"] for r in file_records if r.get("year")})
        indicators = sorted({r["indicator"] for r in file_records if r.get("indicator")})

        meta = REPORT_DESCRIPTIONS.get(filename, {})
        reports.append(
            {
                "filename": filename,
                "title": meta.get("title", filename),
                "document_type": meta.get("document_type", "Official PLFS Report"),
                "publisher": meta.get("publisher", "MoSPI"),
                "page_count": page_count,
                "file_size_bytes": pdf_path.stat().st_size,
                "pdf_available": True,
                "indexing_status": "Indexed" if file_chunks else "Not Indexed",
                "indexed_chunks_count": len(file_chunks),
                "structured_records_count": len(file_records),
                "survey_years": years,
                "indicators": indicators,
                "pdf_url": f"/api/reports/{filename}/pdf",
            }
        )

    return reports


def _parse_pagination(args, default_limit, max_limit):
    """Parse and validate limit/offset query parameters."""
    raw_limit = args.get("limit", default_limit)
    raw_offset = args.get("offset", 0)

    try:
        limit = int(raw_limit)
    except (TypeError, ValueError):
        return None, None, "Query parameter 'limit' must be a positive integer."

    try:
        offset = int(raw_offset)
    except (TypeError, ValueError):
        return None, None, "Query parameter 'offset' must be a non-negative integer."

    if limit < 1:
        return None, None, "Query parameter 'limit' must be at least 1."
    if offset < 0:
        return None, None, "Query parameter 'offset' must be 0 or greater."

    limit = min(limit, max_limit)
    return limit, offset, None


def create_app(test_config=None):
    """Create and configure the TruthLens AI Flask application."""
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    # Configure SQLite database location with environment override support
    configured_db_path = os.getenv("TRUTHLENS_DB_PATH") or str(DEFAULT_HISTORY_DB_PATH)
    db_file_path = Path(configured_db_path).resolve()
    db_file_path.parent.mkdir(parents=True, exist_ok=True)
    app.config["HISTORY_DB_PATH"] = str(db_file_path)

    if test_config:
        app.config.update(test_config)

    # Configure CORS for /api/* endpoints
    allowed_origins_env = os.getenv("TRUTHLENS_ALLOWED_ORIGINS", "").strip()
    if allowed_origins_env:
        origins = [orig.strip() for orig in allowed_origins_env.split(",") if orig.strip()]
    else:
        origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

    CORS(
        app,
        resources={r"/api/*": {"origins": origins}},
        methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "Accept"],
    )

    history_store = HistoryStore(db_path=app.config["HISTORY_DB_PATH"])
    app.extensions["history_store"] = history_store

    # --------------------------------------------------------
    # JSON Error Handlers
    # --------------------------------------------------------

    @app.errorhandler(400)
    def handle_400(error):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": getattr(error, "description", "Bad request."),
                    "error_code": "BAD_REQUEST",
                }
            ),
            400,
        )

    @app.errorhandler(404)
    def handle_404(error):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": getattr(error, "description", "Resource not found."),
                    "error_code": "NOT_FOUND",
                }
            ),
            404,
        )

    @app.errorhandler(405)
    def handle_405(error):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Method not allowed.",
                    "error_code": "METHOD_NOT_ALLOWED",
                }
            ),
            405,
        )

    @app.errorhandler(500)
    def handle_500(error):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Internal server error.",
                    "error_code": "INTERNAL_SERVER_ERROR",
                }
            ),
            500,
        )

    # --------------------------------------------------------
    # Health Check
    # --------------------------------------------------------

    @app.get("/api/health")
    def api_health():
        service = get_verification_service()
        db_ok = history_store.ping()
        return jsonify(
            {
                "ok": True,
                "status": "healthy",
                "service": "TruthLens AI Backend API",
                "history_db": "connected" if db_ok else "unavailable",
                "resources": service.get_resources_status(),
            }
        )

    # --------------------------------------------------------
    # Claim Verification
    # --------------------------------------------------------

    @app.post("/api/verify")
    def api_verify():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": "Request body must be a valid JSON object containing 'claim'.",
                        "error_code": "INVALID_REQUEST",
                    }
                ),
                400,
            )

        if "claim" not in payload:
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": "Missing required field 'claim'.",
                        "error_code": "MISSING_CLAIM",
                    }
                ),
                400,
            )

        claim = payload.get("claim")
        if not isinstance(claim, str) or not claim.strip():
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": "Field 'claim' must be a non-empty string.",
                        "error_code": "EMPTY_CLAIM",
                    }
                ),
                400,
            )

        raw_top_k = payload.get("top_k", TOP_K)
        if isinstance(raw_top_k, bool) or not isinstance(raw_top_k, int) or raw_top_k < 1 or raw_top_k > 25:
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": "Optional field 'top_k' must be an integer between 1 and 25.",
                        "error_code": "INVALID_TOP_K",
                    }
                ),
                400,
            )

        request_id = payload.get("request_id") or payload.get("idempotency_key")
        if request_id and isinstance(request_id, str):
            existing = history_store.get_verification(request_id.strip())
            if existing is not None:
                return jsonify(existing), 200

        result = verify_claim_structured(claim, top_k=raw_top_k)

        if not result.get("ok"):
            error_code = result.get("error_code")
            if error_code in ("EMPTY_CLAIM", "INVALID_CLAIM"):
                return jsonify(result), 400
            return jsonify(result), 500

        if request_id and isinstance(request_id, str) and request_id.strip():
            result["verification_id"] = request_id.strip()

        try:
            saved = history_store.save_verification(result)
            if not saved:
                app.logger.warning(
                    "Verification result was not inserted (may already exist: %s)",
                    result.get("verification_id"),
                )
        except Exception as storage_exc:
            app.logger.error("Failed to persist verification result to SQLite: %s", storage_exc)
            result["storage_warning"] = (
                "Verification completed successfully, but history persistence encountered an error."
            )

        return jsonify(result), 200

    # --------------------------------------------------------
    # Example Claims
    # --------------------------------------------------------

    @app.get("/api/claims/examples")
    def api_claims_examples():
        data = _load_sample_claims()
        claims = data.get("claims", [])
        return jsonify(
            {
                "ok": True,
                "dataset_note": data.get("dataset_note"),
                "reference_anchor": data.get("reference_anchor"),
                "total": len(claims),
                "claims": claims,
            }
        )

    # --------------------------------------------------------
    # Dashboard Analytics
    # --------------------------------------------------------

    @app.get("/api/dashboard")
    def api_dashboard():
        reports = _build_reports_catalog()
        chunks = _load_index_metadata()
        unified = _load_unified_evidence()
        verification_stats = history_store.get_summary_stats()

        available_years = sorted({r["year"] for r in unified if r.get("year")})
        available_indicators = sorted({r["indicator"] for r in unified if r.get("indicator")})
        available_statuses = sorted({r["status"] for r in unified if r.get("status")})

        evidence_by_year = {
            yr: sum(1 for r in unified if r.get("year") == yr)
            for yr in available_years
        }
        source_reports_summary = [
            {
                "filename": r["filename"],
                "title": r.get("title", r["filename"]),
                "indexed_chunks_count": r.get("indexed_chunks_count", 0),
                "structured_records_count": r.get("structured_records_count", 0),
                "survey_years": r.get("survey_years", []),
            }
            for r in reports
        ]

        return jsonify(
            {
                "ok": True,
                "corpus": {
                    "source_reports_count": len(reports),
                    "source_reports": [r["filename"] for r in reports],
                    "indexed_chunks_count": len(chunks),
                    "structured_evidence_count": len(unified),
                    "available_years": available_years,
                    "available_indicators": available_indicators,
                    "available_statuses": available_statuses,
                    "evidence_by_year": evidence_by_year,
                    "source_reports_summary": source_reports_summary,
                },
                "verifications": verification_stats,
            }
        )

    # --------------------------------------------------------
    # Evidence Dataset Explorer
    # --------------------------------------------------------

    @app.get("/api/evidence")
    def api_evidence():
        limit, offset, err = _parse_pagination(
            request.args,
            default_limit=DEFAULT_EVIDENCE_LIMIT,
            max_limit=MAX_EVIDENCE_LIMIT,
        )
        if err:
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": err,
                        "error_code": "INVALID_PAGINATION",
                    }
                ),
                400,
            )

        records = _load_unified_evidence()

        year_filter = request.args.get("year", "").strip()
        indicator_filter = request.args.get("indicator", "").strip().upper()
        source_filter = request.args.get("source_file", "").strip().lower()
        status_filter = request.args.get("status", "").strip().lower()
        geography_filter = request.args.get("geography", "").strip().lower()
        gender_filter = (
            request.args.get("gender") or request.args.get("population") or ""
        ).strip().lower()

        filtered = []
        for rec in records:
            if year_filter and str(rec.get("year", "")).strip() != year_filter:
                continue
            if indicator_filter and str(rec.get("indicator", "")).strip().upper() != indicator_filter:
                continue
            if source_filter and str(rec.get("source_file", "")).strip().lower() != source_filter:
                continue
            if status_filter and str(rec.get("status", "")).strip().lower() != status_filter:
                continue
            if geography_filter and str(rec.get("geography", "")).strip().lower() != geography_filter:
                continue
            if gender_filter and str(rec.get("gender", "")).strip().lower() != gender_filter:
                continue
            filtered.append(rec)

        total = len(filtered)
        page_records = filtered[offset : offset + limit]

        return jsonify(
            {
                "ok": True,
                "total": total,
                "limit": limit,
                "offset": offset,
                "max_limit": MAX_EVIDENCE_LIMIT,
                "records": page_records,
                "available_filters": {
                    "years": sorted({r["year"] for r in records if r.get("year")}),
                    "indicators": sorted({r["indicator"] for r in records if r.get("indicator")}),
                    "source_files": sorted({r["source_file"] for r in records if r.get("source_file")}),
                    "statuses": sorted({r["status"] for r in records if r.get("status")}),
                    "geographies": sorted({r["geography"] for r in records if r.get("geography")}),
                    "genders": sorted({r["gender"] for r in records if r.get("gender")}),
                },
            }
        )

    # --------------------------------------------------------
    # Reports Library & Secure PDF Serving
    # --------------------------------------------------------

    @app.get("/api/reports")
    def api_reports():
        reports = _build_reports_catalog()
        return jsonify(
            {
                "ok": True,
                "total": len(reports),
                "reports": reports,
            }
        )

    @app.get("/api/reports/<path:filename>/pdf")
    def api_report_pdf(filename):
        # Reject any path traversal, encoded traversal, nested paths, or unknown files.
        raw_uri = (request.environ.get("RAW_URI") or request.full_path or "").lower()
        if (
            ".." in filename
            or "/" in filename
            or "\\" in filename
            or "%2e" in raw_uri
            or "%2f" in raw_uri
            or "%5c" in raw_uri
        ):
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": "Invalid report filename.",
                        "error_code": "INVALID_FILENAME",
                    }
                ),
                400,
            )

        if filename not in ALLOWED_REPORT_FILES:
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": "Requested report PDF was not found.",
                        "error_code": "REPORT_NOT_FOUND",
                    }
                ),
                404,
            )

        pdf_path = (RAW_REPORTS_DIR / filename).resolve()
        if pdf_path.parent != RAW_REPORTS_DIR.resolve() or not pdf_path.is_file():
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": "Requested report PDF was not found.",
                        "error_code": "REPORT_NOT_FOUND",
                    }
                ),
                404,
            )

        return send_from_directory(
            RAW_REPORTS_DIR,
            filename,
            mimetype="application/pdf",
            as_attachment=False,
        )

    # --------------------------------------------------------
    # Verification History
    # --------------------------------------------------------

    @app.get("/api/history")
    def api_history_list():
        limit, offset, err = _parse_pagination(
            request.args,
            default_limit=DEFAULT_HISTORY_LIMIT,
            max_limit=MAX_HISTORY_LIMIT,
        )
        if err:
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": err,
                        "error_code": "INVALID_PAGINATION",
                    }
                ),
                400,
            )

        verdict = request.args.get("verdict", "").strip() or None
        search = request.args.get("q", "").strip() or None

        result = history_store.list_verifications(
            limit=limit,
            offset=offset,
            verdict=verdict,
            search=search,
        )
        return jsonify({"ok": True, **result})

    @app.get("/api/history/<verification_id>")
    def api_history_detail(verification_id):
        record = history_store.get_verification(verification_id)
        if record is None:
            return (
                jsonify(
                    {
                        "ok": False,
                        "error": "Verification record not found.",
                        "error_code": "HISTORY_NOT_FOUND",
                    }
                ),
                404,
            )
        return jsonify({"ok": True, "verification": record})

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=False)

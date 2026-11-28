"""
SQLite-backed verification history persistence for TruthLens AI.

Stores only completed, valid verification executions using parameterized SQL
queries and preserves the complete structured verification JSON.
"""

import json
from pathlib import Path
import sqlite3
import threading


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HISTORY_DB_PATH = (
    PROJECT_ROOT / "data" / "history" / "verification_history.db"
)

MAX_HISTORY_LIMIT = 200


class HistoryStore:
    """Thread-safe SQLite repository for TruthLens AI verification history."""

    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DEFAULT_HISTORY_DB_PATH
        self._lock = threading.Lock()
        self._initialize_db()

    def _connect(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize_db(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS verifications (
                        verification_id TEXT PRIMARY KEY,
                        timestamp TEXT NOT NULL,
                        original_claim TEXT NOT NULL,
                        verdict TEXT NOT NULL,
                        claimed_value REAL,
                        official_value REAL,
                        indicator TEXT,
                        survey_year TEXT,
                        geography TEXT,
                        population TEXT,
                        statistical_status TEXT,
                        result_json TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_verifications_timestamp
                    ON verifications (timestamp DESC)
                    """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_verifications_verdict
                    ON verifications (verdict)
                    """
                )
                conn.commit()

    def ping(self):
        """Verify SQLite database connectivity."""
        with self._connect() as conn:
            conn.execute("SELECT 1").fetchone()
        return True

    def save_verification(self, result):
        """
        Persist a successful verification result in SQLite.

        Returns True if inserted, False if skipped (failed execution) or if
        the verification_id already exists.
        """
        if not isinstance(result, dict):
            return False
        if result.get("ok") is not True:
            return False
        if result.get("verdict") == "ERROR":
            return False

        verification_id = result.get("verification_id")
        timestamp = result.get("timestamp")
        original_claim = result.get("original_claim")
        verdict = result.get("verdict")

        if not verification_id or not timestamp or not original_claim or not verdict:
            return False

        serialized = json.dumps(result, ensure_ascii=False)

        with self._lock:
            with self._connect() as conn:
                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO verifications (
                        verification_id,
                        timestamp,
                        original_claim,
                        verdict,
                        claimed_value,
                        official_value,
                        indicator,
                        survey_year,
                        geography,
                        population,
                        statistical_status,
                        result_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(verification_id),
                        str(timestamp),
                        str(original_claim),
                        str(verdict),
                        result.get("claimed_value"),
                        result.get("official_value"),
                        result.get("indicator"),
                        result.get("survey_year"),
                        result.get("geography"),
                        result.get("population"),
                        result.get("statistical_status"),
                        serialized,
                    ),
                )
                conn.commit()
                return cursor.rowcount == 1

    def get_verification(self, verification_id):
        """Return the complete stored verification JSON for a given ID, or None."""
        if not verification_id or not isinstance(verification_id, str):
            return None

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT result_json
                FROM verifications
                WHERE verification_id = ?
                """,
                (verification_id,),
            ).fetchone()

        if row is None:
            return None

        return json.loads(row["result_json"])

    def list_verifications(
        self,
        limit=50,
        offset=0,
        verdict=None,
        search=None,
    ):
        """Return paginated verification summaries ordered newest-first."""
        limit = max(1, min(int(limit), MAX_HISTORY_LIMIT))
        offset = max(0, int(offset))

        where_clauses = []
        params = []

        if verdict:
            where_clauses.append("UPPER(verdict) = UPPER(?)")
            params.append(str(verdict).strip())

        if search:
            where_clauses.append("LOWER(original_claim) LIKE ?")
            params.append(f"%{str(search).strip().lower()}%")

        where_sql = ""
        if where_clauses:
            where_sql = "WHERE " + " AND ".join(where_clauses)

        with self._connect() as conn:
            total_row = conn.execute(
                f"SELECT COUNT(*) AS cnt FROM verifications {where_sql}",
                tuple(params),
            ).fetchone()
            total = int(total_row["cnt"]) if total_row else 0

            rows = conn.execute(
                f"""
                SELECT
                    verification_id,
                    timestamp,
                    original_claim,
                    verdict,
                    claimed_value,
                    official_value,
                    indicator,
                    survey_year,
                    geography,
                    population,
                    statistical_status
                FROM verifications
                {where_sql}
                ORDER BY timestamp DESC, rowid DESC
                LIMIT ? OFFSET ?
                """,
                tuple(params) + (limit, offset),
            ).fetchall()

        items = [dict(row) for row in rows]
        return {
            "items": items,
            "total": total,
            "limit": limit,
            "offset": offset,
            "max_limit": MAX_HISTORY_LIMIT,
        }

    def get_summary_stats(self):
        """Compute genuine aggregate verification counts from SQLite."""
        with self._connect() as conn:
            total_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM verifications"
            ).fetchone()
            total_verified = int(total_row["cnt"]) if total_row else 0

            grouped_rows = conn.execute(
                """
                SELECT verdict, COUNT(*) AS cnt
                FROM verifications
                GROUP BY verdict
                """
            ).fetchall()

            recent_rows = conn.execute(
                """
                SELECT
                    verification_id,
                    timestamp,
                    original_claim,
                    verdict,
                    claimed_value,
                    official_value,
                    indicator,
                    survey_year
                FROM verifications
                ORDER BY timestamp DESC, rowid DESC
                LIMIT 5
                """
            ).fetchall()

            timeline_rows = conn.execute(
                """
                SELECT
                    substr(timestamp, 1, 10) AS date,
                    COUNT(*) AS count
                FROM verifications
                GROUP BY substr(timestamp, 1, 10)
                ORDER BY date ASC
                """
            ).fetchall()

        verdict_counts = {row["verdict"]: int(row["cnt"]) for row in grouped_rows}
        activity_timeline = [
            {"date": row["date"], "count": int(row["count"])}
            for row in timeline_rows
            if row["date"]
        ]

        match_count = (
            verdict_counts.get("MATCH", 0)
            + verdict_counts.get("SINGLE-SOURCE MATCH", 0)
        )
        mismatch_count = (
            verdict_counts.get("MISMATCH", 0)
            + verdict_counts.get("SINGLE-SOURCE MISMATCH", 0)
        )
        inconclusive_count = (
            verdict_counts.get("INSUFFICIENT EVIDENCE", 0)
            + verdict_counts.get("CONFLICTING SOURCES", 0)
            + verdict_counts.get("UNVERIFIABLE", 0)
        )

        return {
            "total_verified": total_verified,
            "match_count": match_count,
            "mismatch_count": mismatch_count,
            "inconclusive_count": inconclusive_count,
            "verdict_counts": verdict_counts,
            "recent_verifications": [dict(row) for row in recent_rows],
            "activity_timeline": activity_timeline,
        }

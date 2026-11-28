import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Clock,
  ExternalLink,
  Eye,
  FileCheck2,
  Filter,
  History,
  RotateCcw,
  Search,
  SearchCheck,
} from "lucide-react";
import { getHistory, getHistoryDetail, getReportPdfUrl } from "../api/client";
import EmptyState from "../components/common/EmptyState";
import ErrorBanner from "../components/common/ErrorBanner";
import EvidenceChunkCard from "../components/common/EvidenceChunkCard";
import LoadingSkeleton from "../components/common/LoadingSkeleton";
import Modal from "../components/common/Modal";
import VerdictBadge from "../components/common/VerdictBadge";
import PageHeader from "../components/layout/PageHeader";

function formatTimestamp(ts) {
  if (!ts) return "—";
  const d = new Date(ts);
  return Number.isNaN(d.getTime()) ? ts : d.toLocaleString();
}

function formatPercent(val) {
  if (val === null || val === undefined || val === "") return "—";
  return `${val}%`;
}

export default function HistoryPage() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Filters & Pagination
  const [searchQuery, setSearchQuery] = useState("");
  const [verdictFilter, setVerdictFilter] = useState("");
  const [limit, setLimit] = useState(15);
  const [offset, setOffset] = useState(0);

  // Detail Modal State
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  async function loadHistory() {
    setLoading(true);
    setError("");
    try {
      const res = await getHistory({
        q: searchQuery,
        verdict: verdictFilter,
        limit,
        offset,
      });
      setItems(res.verifications || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(err.message || "Failed to load verification history.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadHistory();
  }, [offset, limit, verdictFilter]);

  function handleSearchSubmit(e) {
    e.preventDefault();
    setOffset(0);
    loadHistory();
  }

  function handleResetFilters() {
    setSearchQuery("");
    setVerdictFilter("");
    setOffset(0);
  }

  async function openDetail(item) {
    if (item.retrieved_evidence || item.cross_document_evidence) {
      setSelectedRecord(item);
      return;
    }

    setDetailLoading(true);
    setSelectedRecord(item);
    try {
      const full = await getHistoryDetail(item.verification_id);
      setSelectedRecord(full);
    } catch {
      // Keep basic item if detailed fetch fails
    } finally {
      setDetailLoading(false);
    }
  }

  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / limit));

  return (
    <div>
      <PageHeader
        title="Verification Audit History"
        subtitle="Immutable audit trail of past statistical claim fact-checks stored in SQLite."
        actions={
          <Link to="/verify" className="btn btn-primary btn-sm">
            <SearchCheck size={14} />
            <span>Verify New Claim</span>
          </Link>
        }
      />

      <ErrorBanner title="History Error" message={error} />

      {/* Filter Toolbar */}
      <div className="card" style={{ marginBottom: "20px" }}>
        <form onSubmit={handleSearchSubmit} className="filters-bar">
          <div className="filter-field" style={{ minWidth: "220px", flex: 2 }}>
            <label htmlFor="history-search">Search Claim Text</label>
            <div style={{ position: "relative" }}>
              <input
                id="history-search"
                type="text"
                className="input-control"
                placeholder="e.g. WPR 54.2% or Rural 2022-23"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          </div>

          <div className="filter-field" style={{ minWidth: "160px" }}>
            <label htmlFor="history-verdict">Filter by Verdict</label>
            <select
              id="history-verdict"
              className="input-control"
              value={verdictFilter}
              onChange={(e) => {
                setVerdictFilter(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">All Verdicts</option>
              <option value="MATCH">MATCH</option>
              <option value="MISMATCH">MISMATCH</option>
              <option value="INSUFFICIENT EVIDENCE">INSUFFICIENT EVIDENCE</option>
              <option value="UNVERIFIABLE">UNVERIFIABLE</option>
            </select>
          </div>

          <div className="filter-field" style={{ minWidth: "130px" }}>
            <label htmlFor="history-limit">Rows / Page</label>
            <select
              id="history-limit"
              className="input-control"
              value={limit}
              onChange={(e) => {
                setLimit(Number(e.target.value));
                setOffset(0);
              }}
            >
              <option value={10}>10 rows</option>
              <option value={15}>15 rows</option>
              <option value={30}>30 rows</option>
            </select>
          </div>

          <div style={{ display: "flex", gap: "8px" }}>
            <button type="submit" className="btn btn-primary btn-sm" style={{ height: "38px" }}>
              <Search size={14} />
              <span>Search</span>
            </button>
            {(searchQuery || verdictFilter) && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleResetFilters}
                style={{ height: "38px" }}
              >
                <RotateCcw size={14} />
                <span>Reset</span>
              </button>
            )}
          </div>
        </form>
      </div>

      {/* Main History Table */}
      <div className="card">
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "14px", flexWrap: "wrap", gap: "8px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <History size={16} color="var(--brand-primary)" />
            <span style={{ fontWeight: 700, fontSize: "0.95rem" }}>
              Verification Records ({total})
            </span>
          </div>
          {total > 0 && (
            <span style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>
              Showing {offset + 1}–{Math.min(offset + limit, total)} of {total}
            </span>
          )}
        </div>

        {loading ? (
          <LoadingSkeleton lines={6} />
        ) : items.length === 0 && (searchQuery || verdictFilter) ? (
          <EmptyState
            icon={History}
            title="No matching history found"
            description="No verification submissions match your active search filters."
            action={
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleResetFilters}
              >
                Reset Search Filters
              </button>
            }
          />
        ) : items.length === 0 ? (
          <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
            <div
              style={{
                background: "var(--status-inconclusive-bg)",
                border: "1.5px solid var(--status-inconclusive-border)",
                borderRadius: "var(--radius-sm)",
                padding: "12px 16px",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                flexWrap: "wrap",
                gap: "10px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <span className="badge badge-inconclusive" style={{ fontWeight: 800 }}>DEMO DATA</span>
                <span style={{ fontSize: "0.86rem", color: "var(--status-inconclusive-text)", fontWeight: 600 }}>
                  Showing 3 illustrative demonstration records. Zero live claims have been submitted yet in this instance.
                </span>
              </div>
              <Link to="/verify" className="btn btn-primary btn-sm">
                Verify a Live Claim
              </Link>
            </div>

            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Type</th>
                    <th>Timestamp</th>
                    <th>Verdict</th>
                    <th>Claim</th>
                    <th>Claimed</th>
                    <th>Official</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    {
                      verification_id: "DEMO-001",
                      timestamp: new Date().toISOString(),
                      original_claim:
                        "According to PLFS 2022-23, the Worker Population Ratio for rural persons aged 15 years and above under Current Weekly Status was 54.2%.",
                      verdict: "MATCH",
                      claimed_value: 54.2,
                      official_value: 54.2,
                      explanation:
                        "Full match confirmed against official PLFS 2022-23 reports (kb1, kb2, kb3).",
                    },
                    {
                      verification_id: "DEMO-002",
                      timestamp: new Date(Date.now() - 3600000).toISOString(),
                      original_claim:
                        "In PLFS 2022-23, rural Worker Population Ratio was 55.2% under Current Weekly Status.",
                      verdict: "MISMATCH",
                      claimed_value: 55.2,
                      official_value: 54.2,
                      explanation:
                        "Mismatch: Claimed 55.2%, but official government reports state 54.2%.",
                    },
                    {
                      verification_id: "DEMO-003",
                      timestamp: new Date(Date.now() - 7200000).toISOString(),
                      original_claim:
                        "According to PLFS 2024-25, the Worker Population Ratio was 56.0% under Usual Status.",
                      verdict: "INSUFFICIENT EVIDENCE",
                      claimed_value: 56.0,
                      official_value: null,
                      explanation:
                        "Abstention: PLFS 2024-25 survey reports are not published; system abstains.",
                    },
                  ].map((demoItem) => (
                    <tr key={demoItem.verification_id}>
                      <td>
                        <span className="badge badge-inconclusive" style={{ fontSize: "0.7rem", fontWeight: 800 }}>
                          DEMO
                        </span>
                      </td>
                      <td style={{ whiteSpace: "nowrap", fontSize: "0.82rem" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: "5px" }}>
                          <Clock size={13} color="var(--text-secondary)" />
                          <span>{formatTimestamp(demoItem.timestamp)}</span>
                        </div>
                      </td>
                      <td>
                        <VerdictBadge verdict={demoItem.verdict} />
                      </td>
                      <td>
                        <div style={{ maxWidth: "340px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={demoItem.original_claim}>
                          {demoItem.original_claim}
                        </div>
                      </td>
                      <td>
                        <strong>{formatPercent(demoItem.claimed_value)}</strong>
                      </td>
                      <td>
                        <strong style={{ color: "var(--brand-primary)" }}>
                          {formatPercent(demoItem.official_value)}
                        </strong>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => setSelectedRecord(demoItem)}
                        >
                          <Eye size={13} />
                          <span>Audit Log</span>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Verdict</th>
                  <th>Claim</th>
                  <th>Claimed</th>
                  <th>Official</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.verification_id}>
                    <td style={{ whiteSpace: "nowrap", fontSize: "0.82rem" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: "5px" }}>
                        <Clock size={13} color="var(--text-secondary)" />
                        <span>{formatTimestamp(item.timestamp)}</span>
                      </div>
                    </td>
                    <td>
                      <VerdictBadge verdict={item.verdict} />
                    </td>
                    <td>
                      <div style={{ maxWidth: "340px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={item.original_claim}>
                        {item.original_claim}
                      </div>
                    </td>
                    <td>
                      <strong>{formatPercent(item.claimed_value)}</strong>
                    </td>
                    <td>
                      <strong style={{ color: "var(--brand-primary)" }}>
                        {formatPercent(item.official_value)}
                      </strong>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => openDetail(item)}
                      >
                        <Eye size={13} />
                        <span>Audit Log</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Bar */}
        {!loading && total > limit && (
          <div className="pagination-bar">
            <span>
              Page {currentPage} of {totalPages}
            </span>
            <div style={{ display: "flex", gap: "8px" }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={offset === 0}
                onClick={() => setOffset((prev) => Math.max(0, prev - limit))}
              >
                <ArrowLeft size={14} />
                <span>Previous</span>
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={offset + limit >= total}
                onClick={() => setOffset((prev) => prev + limit)}
              >
                <span>Next</span>
                <ArrowRight size={14} />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Full Audit Detail Modal */}
      <Modal
        isOpen={Boolean(selectedRecord)}
        onClose={() => setSelectedRecord(null)}
        title={`Audit Trail: ${selectedRecord?.verification_id || "Verification Record"}`}
      >
        {selectedRecord && (
          <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: "10px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <VerdictBadge verdict={selectedRecord.verdict} />
                {selectedRecord.confidence !== null && selectedRecord.confidence !== undefined && (
                  <span className="meta-pill">Confidence: {selectedRecord.confidence}</span>
                )}
              </div>
              <span style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>
                Recorded {formatTimestamp(selectedRecord.timestamp)}
              </span>
            </div>

            <div style={{ background: "var(--bg-secondary)", padding: "14px", borderRadius: "var(--radius-sm)", borderLeft: "4px solid var(--brand-primary)" }}>
              <strong style={{ display: "block", fontSize: "0.82rem", textTransform: "uppercase", color: "var(--text-secondary)", marginBottom: "4px" }}>
                Original Claim
              </strong>
              <div style={{ fontSize: "0.95rem", fontStyle: "italic" }}>
                “{selectedRecord.original_claim}”
              </div>
            </div>

            <div>
              <strong style={{ display: "block", fontSize: "0.86rem", marginBottom: "4px" }}>
                Explanation:
              </strong>
              <p style={{ margin: 0, fontSize: "0.92rem", color: "var(--text-primary)" }}>
                {selectedRecord.explanation || "No explanation recorded."}
              </p>
            </div>

            {/* Figures Comparison */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
              <div className="meta-pill" style={{ padding: "10px 14px" }}>
                <strong>Claimed Value:</strong> {formatPercent(selectedRecord.claimed_value)}
              </div>
              <div className="meta-pill" style={{ padding: "10px 14px", background: "var(--brand-primary-soft)", color: "var(--brand-primary)" }}>
                <strong>Official Verified Value:</strong> {formatPercent(selectedRecord.official_value)}
              </div>
            </div>

            {/* Cross Document Sources */}
            {selectedRecord.cross_document_evidence?.sources?.length > 0 && (
              <div>
                <strong style={{ display: "block", fontSize: "0.88rem", marginBottom: "8px" }}>
                  Cross-Document Evidence Sources
                </strong>
                <div className="table-scroll">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Report</th>
                        <th>PDF Page</th>
                        <th>Indicator</th>
                        <th>Year</th>
                        <th>Status</th>
                        <th>Official Value</th>
                        <th>Source PDF</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedRecord.cross_document_evidence.sources.map((src, idx) => (
                        <tr key={idx}>
                          <td><strong>{src.source_file}</strong></td>
                          <td>p. {src.page_number ?? "—"}</td>
                          <td>{src.indicator}</td>
                          <td>{src.year}</td>
                          <td>{src.status}</td>
                          <td><strong>{formatPercent(src.value)}</strong></td>
                          <td>
                            <a
                              href={getReportPdfUrl(src.source_file, src.page_number)}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="btn btn-secondary btn-sm"
                            >
                              <span>Page {src.page_number}</span>
                              <ExternalLink size={12} />
                            </a>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Retrieved Evidence Chunks */}
            {selectedRecord.retrieved_evidence?.length > 0 && (
              <div>
                <strong style={{ display: "block", fontSize: "0.88rem", marginBottom: "8px" }}>
                  Retrieved Supporting Chunks ({selectedRecord.retrieved_evidence.length})
                </strong>
                <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                  {selectedRecord.retrieved_evidence.map((chunk, idx) => (
                    <EvidenceChunkCard
                      key={chunk.chunk_id || idx}
                      chunk={chunk}
                      rank={idx + 1}
                      defaultExpanded={false}
                    />
                  ))}
                </div>
              </div>
            )}

            <div style={{ display: "flex", justifyContent: "flex-end", marginTop: "10px" }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setSelectedRecord(null)}
              >
                Close Audit Log
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

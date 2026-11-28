import { useEffect, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Database,
  ExternalLink,
  Eye,
  FileSearch,
  Filter,
  RefreshCw,
  RotateCcw,
} from "lucide-react";
import { getEvidence, getReportPdfUrl } from "../api/client";
import EmptyState from "../components/common/EmptyState";
import ErrorBanner from "../components/common/ErrorBanner";
import LoadingSkeleton from "../components/common/LoadingSkeleton";
import Modal from "../components/common/Modal";
import EvidenceComparison from "../components/common/EvidenceComparison";
import PageHeader from "../components/layout/PageHeader";

export default function EvidenceExplorerPage() {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [availableFilters, setAvailableFilters] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Filter & Pagination State
  const [year, setYear] = useState("");
  const [indicator, setIndicator] = useState("");
  const [sourceFile, setSourceFile] = useState("");
  const [status, setStatus] = useState("");
  const [geography, setGeography] = useState("");
  const [gender, setGender] = useState("");
  const [limit, setLimit] = useState(20);
  const [offset, setOffset] = useState(0);

  // Record Inspection Modal State
  const [selectedRecord, setSelectedRecord] = useState(null);

  async function fetchRecords(resetOffset = false) {
    setLoading(true);
    setError("");
    const currentOffset = resetOffset ? 0 : offset;
    if (resetOffset) setOffset(0);

    try {
      const res = await getEvidence({
        year,
        indicator,
        source_file: sourceFile,
        status,
        geography,
        gender,
        limit,
        offset: currentOffset,
      });

      setRecords(res.records || []);
      setTotal(res.total || 0);
      if (res.available_filters) {
        setAvailableFilters(res.available_filters);
      }
    } catch (err) {
      setError(err.message || "Failed to load evidence records.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchRecords(false);
  }, [offset, limit, year, indicator, sourceFile, status, geography, gender]);

  function handleResetFilters() {
    setYear("");
    setIndicator("");
    setSourceFile("");
    setStatus("");
    setGeography("");
    setGender("");
    setOffset(0);
  }

  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / limit));

  return (
    <div>
      <PageHeader
        title="Evidence Dataset Explorer"
        subtitle="Browse and filter officially verified MoSPI PLFS statistical records with cited PDF page anchors."
        actions={
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => fetchRecords(false)}
            disabled={loading}
          >
            <RefreshCw size={14} className={loading ? "spin" : ""} />
            <span>Refresh</span>
          </button>
        }
      />

      <ErrorBanner title="Evidence Retrieval Error" message={error} />

      {/* Cross-Report Evidence Corroboration Comparison Tool */}
      <div style={{ marginBottom: "24px" }}>
        <EvidenceComparison />
      </div>

      {/* Filter Toolbar */}
      <div className="card" style={{ marginBottom: "20px" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "14px", flexWrap: "wrap", gap: "8px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px", fontWeight: 700, fontSize: "0.95rem" }}>
            <Filter size={16} color="var(--brand-primary)" />
            <span>Filter Official Records</span>
          </div>
          {(year || indicator || sourceFile || status || geography || gender) && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={handleResetFilters}
            >
              <RotateCcw size={13} />
              <span>Reset Filters</span>
            </button>
          )}
        </div>

        <div className="filters-bar">
          {/* Year Filter */}
          <div className="filter-field">
            <label htmlFor="filter-year">Survey Year</label>
            <select
              id="filter-year"
              className="input-control"
              value={year}
              onChange={(e) => {
                setYear(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">All Years</option>
              {(availableFilters.years || []).map((y) => (
                <option key={y} value={y}>
                  PLFS {y}
                </option>
              ))}
            </select>
          </div>

          {/* Indicator Filter */}
          <div className="filter-field">
            <label htmlFor="filter-indicator">Indicator</label>
            <select
              id="filter-indicator"
              className="input-control"
              value={indicator}
              onChange={(e) => {
                setIndicator(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">All Indicators</option>
              {(availableFilters.indicators || []).map((ind) => (
                <option key={ind} value={ind}>
                  {ind}
                </option>
              ))}
            </select>
          </div>

          {/* Source File Filter */}
          <div className="filter-field">
            <label htmlFor="filter-source">Source Report</label>
            <select
              id="filter-source"
              className="input-control"
              value={sourceFile}
              onChange={(e) => {
                setSourceFile(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">All Reports</option>
              {(availableFilters.source_files || []).map((f) => (
                <option key={f} value={f}>
                  {f}
                </option>
              ))}
            </select>
          </div>

          {/* Activity Status Filter */}
          <div className="filter-field">
            <label htmlFor="filter-status">Activity Status</label>
            <select
              id="filter-status"
              className="input-control"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">All Statuses</option>
              {(availableFilters.statuses || []).map((st) => (
                <option key={st} value={st}>
                  {st.toUpperCase()}
                </option>
              ))}
            </select>
          </div>

          {/* Geography Filter */}
          <div className="filter-field">
            <label htmlFor="filter-geo">Geography</label>
            <select
              id="filter-geo"
              className="input-control"
              value={geography}
              onChange={(e) => {
                setGeography(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">All Geographies</option>
              {(availableFilters.geographies || []).map((g) => (
                <option key={g} value={g}>
                  {g.charAt(0).toUpperCase() + g.slice(1)}
                </option>
              ))}
            </select>
          </div>

          {/* Gender / Population Filter */}
          <div className="filter-field">
            <label htmlFor="filter-gender">Gender / Population</label>
            <select
              id="filter-gender"
              className="input-control"
              value={gender}
              onChange={(e) => {
                setGender(e.target.value);
                setOffset(0);
              }}
            >
              <option value="">All Populations</option>
              {(availableFilters.genders || []).map((gn) => (
                <option key={gn} value={gn}>
                  {gn.charAt(0).toUpperCase() + gn.slice(1)}
                </option>
              ))}
            </select>
          </div>

          {/* Page Size */}
          <div className="filter-field">
            <label htmlFor="filter-limit">Records / Page</label>
            <select
              id="filter-limit"
              className="input-control"
              value={limit}
              onChange={(e) => {
                setLimit(Number(e.target.value));
                setOffset(0);
              }}
            >
              <option value={10}>10 records</option>
              <option value={20}>20 records</option>
              <option value={50}>50 records</option>
            </select>
          </div>
        </div>
      </div>

      {/* Main Evidence Records Table */}
      <div className="card">
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "14px", flexWrap: "wrap", gap: "8px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Database size={16} color="var(--brand-primary)" />
            <span style={{ fontWeight: 700, fontSize: "0.95rem" }}>
              Matching Records ({total})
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
        ) : records.length === 0 ? (
          <EmptyState
            icon={FileSearch}
            title="No statistical records match your filters"
            description="Try loosening your filters or resetting to view all official unified records."
            action={
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleResetFilters}
              >
                Reset All Filters
              </button>
            }
          />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Report</th>
                  <th>PDF Page</th>
                  <th>Year</th>
                  <th>Indicator</th>
                  <th>Status</th>
                  <th>Geography</th>
                  <th>Population</th>
                  <th>Official Value</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {records.map((rec, idx) => (
                  <tr key={rec.evidence_id || `${rec.source_file}-${idx}`}>
                    <td>
                      <strong style={{ color: "var(--brand-primary)" }}>
                        {rec.source_file}
                      </strong>
                    </td>
                    <td>
                      <span className="meta-pill" style={{ background: "var(--bg-secondary)" }}>
                        p. {rec.page_number ?? "—"}
                      </span>
                    </td>
                    <td>{rec.year}</td>
                    <td>
                      <strong>{rec.indicator}</strong>
                    </td>
                    <td>
                      <span style={{ textTransform: "uppercase", fontSize: "0.82rem" }}>
                        {rec.status}
                      </span>
                    </td>
                    <td style={{ textTransform: "capitalize" }}>{rec.geography}</td>
                    <td style={{ textTransform: "capitalize" }}>{rec.gender || rec.population}</td>
                    <td>
                      <span style={{ fontWeight: 800, color: "var(--text-primary)" }}>
                        {rec.value !== undefined && rec.value !== null ? `${rec.value}%` : "—"}
                      </span>
                    </td>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => setSelectedRecord(rec)}
                          title="Inspect raw evidence record"
                        >
                          <Eye size={13} />
                          <span>Inspect</span>
                        </button>
                        {rec.source_file && rec.page_number && (
                          <a
                            href={getReportPdfUrl(rec.source_file, rec.page_number)}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="btn btn-secondary btn-sm"
                            title="Open official PDF at cited page"
                          >
                            <ExternalLink size={13} />
                          </a>
                        )}
                      </div>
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

      {/* Record Inspection Modal */}
      <Modal
        isOpen={Boolean(selectedRecord)}
        onClose={() => setSelectedRecord(null)}
        title={`Record Details: ${selectedRecord?.indicator || "Statistical Record"}`}
      >
        {selectedRecord && (
          <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "10px" }}>
              <div className="meta-pill" style={{ padding: "8px 12px" }}>
                <strong>Source:</strong> {selectedRecord.source_file}
              </div>
              <div className="meta-pill" style={{ padding: "8px 12px" }}>
                <strong>PDF Page:</strong> {selectedRecord.page_number ?? "—"}
              </div>
              <div className="meta-pill" style={{ padding: "8px 12px" }}>
                <strong>Survey Year:</strong> {selectedRecord.year}
              </div>
              <div className="meta-pill" style={{ padding: "8px 12px" }}>
                <strong>Indicator:</strong> {selectedRecord.indicator}
              </div>
              <div className="meta-pill" style={{ padding: "8px 12px" }}>
                <strong>Activity Status:</strong> {String(selectedRecord.status || "").toUpperCase()}
              </div>
              <div className="meta-pill" style={{ padding: "8px 12px" }}>
                <strong>Geography:</strong> {selectedRecord.geography}
              </div>
              <div className="meta-pill" style={{ padding: "8px 12px" }}>
                <strong>Population:</strong> {selectedRecord.gender || selectedRecord.population}
              </div>
              <div className="meta-pill" style={{ padding: "8px 12px", background: "var(--brand-primary-soft)", color: "var(--brand-primary)", fontWeight: 700 }}>
                <strong>Official Value:</strong> {selectedRecord.value}%
              </div>
            </div>

            {selectedRecord.raw_text && (
              <div>
                <strong style={{ display: "block", marginBottom: "6px", fontSize: "0.85rem" }}>
                  Extracted Context Text:
                </strong>
                <pre
                  style={{
                    background: "var(--bg-secondary)",
                    padding: "12px",
                    borderRadius: "var(--radius-sm)",
                    border: "1px solid var(--border-color)",
                    whiteSpace: "pre-wrap",
                    fontSize: "0.84rem",
                    fontFamily: "monospace",
                    maxHeight: "220px",
                    overflowY: "auto",
                  }}
                >
                  {selectedRecord.raw_text}
                </pre>
              </div>
            )}

            <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "8px" }}>
              {selectedRecord.source_file && selectedRecord.page_number && (
                <a
                  href={getReportPdfUrl(selectedRecord.source_file, selectedRecord.page_number)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-primary btn-sm"
                >
                  <ExternalLink size={14} />
                  <span>Open PDF at Page {selectedRecord.page_number}</span>
                </a>
              )}
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setSelectedRecord(null)}
              >
                Close
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

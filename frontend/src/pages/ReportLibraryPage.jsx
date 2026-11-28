import { useEffect, useState } from "react";
import {
  BookOpen,
  Calendar,
  CheckCircle2,
  Database,
  ExternalLink,
  Eye,
  FileCheck2,
  FileText,
  Layers,
  RefreshCw,
  Shield,
} from "lucide-react";
import { getReports } from "../api/client";
import EmptyState from "../components/common/EmptyState";
import ErrorBanner from "../components/common/ErrorBanner";
import LoadingSkeleton from "../components/common/LoadingSkeleton";
import Modal from "../components/common/Modal";
import PageHeader from "../components/layout/PageHeader";

function formatBytes(bytes) {
  if (!bytes) return "—";
  const mb = bytes / (1024 * 1024);
  return `${mb.toFixed(1)} MB`;
}

export default function ReportLibraryPage() {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [previewPdf, setPreviewPdf] = useState(null);

  async function loadReports() {
    setLoading(true);
    setError("");
    try {
      const res = await getReports();
      setReports(res.reports || []);
    } catch (err) {
      setError(err.message || "Failed to load report catalog.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadReports();
  }, []);

  return (
    <div>
      <PageHeader
        title="Official PLFS Report Library"
        subtitle="Government of India Ministry of Statistics and Programme Implementation (MoSPI) source annual reports."
        actions={
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={loadReports}
            disabled={loading}
          >
            <RefreshCw size={14} className={loading ? "spin" : ""} />
            <span>Refresh</span>
          </button>
        }
      />

      <ErrorBanner title="Report Library Error" message={error} />

      {/* Methodology Context Card */}
      <div className="card" style={{ marginBottom: "22px" }}>
        <div style={{ display: "flex", alignItems: "flex-start", gap: "14px" }}>
          <div
            style={{
              width: "38px",
              height: "38px",
              borderRadius: "8px",
              background: "var(--brand-primary-soft)",
              color: "var(--brand-primary)",
              display: "grid",
              placeItems: "center",
              flexShrink: 0,
            }}
          >
            <Shield size={20} />
          </div>
          <div>
            <h2 style={{ fontSize: "0.98rem", fontWeight: 700, margin: "0 0 4px 0" }}>
              Authoritative Ground-Truth Corpus
            </h2>
            <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", margin: 0, lineHeight: 1.5 }}>
              TruthLens AI answers statistical employment questions strictly by retrieving and cross-referencing published figures from official MoSPI Periodic Labour Force Survey (PLFS) reports. Every extracted table and text chunk preserves its exact source filename and physical PDF page number for reproducible audit trails.
            </p>
          </div>
        </div>
      </div>

      {loading && (
        <div className="reports-grid">
          <LoadingSkeleton lines={5} />
          <LoadingSkeleton lines={5} />
          <LoadingSkeleton lines={5} />
        </div>
      )}

      {!loading && reports.length === 0 && (
        <EmptyState
          icon={BookOpen}
          title="No reports found"
          description="Official PLFS PDF reports were not found in the reports directory."
        />
      )}

      {!loading && reports.length > 0 && (
        <div className="reports-grid">
          {reports.map((rpt) => (
            <div key={rpt.filename} className="card report-card interactive-card">
              <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                {/* Header Cover Badge */}
                <div className="report-cover-badge">
                  <div className="report-icon-box">
                    <FileText size={22} />
                    <span>PDF</span>
                  </div>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "4px" }}>
                      <span className="meta-pill" style={{ background: "var(--bg-card)", fontWeight: 700, color: "var(--brand-primary)" }}>
                        {rpt.filename}
                      </span>
                      <span className="badge badge-match" style={{ fontSize: "0.72rem" }}>
                        <CheckCircle2 size={11} />
                        <span>{rpt.indexing_status}</span>
                      </span>
                    </div>
                    <h3 style={{ fontSize: "0.95rem", fontWeight: 700, margin: 0, lineHeight: 1.3 }}>
                      {rpt.title}
                    </h3>
                  </div>
                </div>

                {/* Metadata Pills */}
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px", fontSize: "0.82rem" }}>
                  <div className="meta-pill">
                    <strong>Publisher:</strong> {rpt.publisher}
                  </div>
                  <div className="meta-pill">
                    <strong>Pages:</strong> {rpt.page_count} pages
                  </div>
                  <div className="meta-pill">
                    <strong>File Size:</strong> {formatBytes(rpt.file_size_bytes)}
                  </div>
                  <div className="meta-pill">
                    <strong>Survey Years:</strong> {(rpt.survey_years || []).join(", ") || "—"}
                  </div>
                </div>

                {/* Indexing Stats */}
                <div
                  style={{
                    padding: "10px 12px",
                    borderRadius: "var(--radius-sm)",
                    background: "var(--bg-secondary)",
                    border: "1px solid var(--border-color)",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    fontSize: "0.82rem",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                    <Database size={13} color="var(--brand-primary)" />
                    <span><strong>{rpt.indexed_chunks_count}</strong> indexed chunks</span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                    <Layers size={13} color="var(--brand-primary)" />
                    <span><strong>{rpt.structured_records_count}</strong> fact records</span>
                  </div>
                </div>

                {/* Indicators Pill List */}
                <div>
                  <span style={{ fontSize: "0.78rem", fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase", letterSpacing: "0.04em", display: "block", marginBottom: "6px" }}>
                    Indexed Indicators
                  </span>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
                    {(rpt.indicators || []).map((ind) => (
                      <span key={ind} className="meta-pill" style={{ background: "var(--bg-secondary)", fontSize: "0.76rem" }}>
                        {ind}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Action Buttons */}
              <div style={{ display: "flex", gap: "10px", borderTop: "1px solid var(--border-color)", paddingTop: "14px" }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  style={{ flex: 1 }}
                  onClick={() => setPreviewPdf(rpt)}
                >
                  <Eye size={14} />
                  <span>Preview in App</span>
                </button>
                <a
                  href={rpt.pdf_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-primary btn-sm"
                  title="Open full PDF in new tab"
                >
                  <ExternalLink size={14} />
                  <span>Open Tab</span>
                </a>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* PDF In-App Preview Modal */}
      <Modal
        isOpen={Boolean(previewPdf)}
        onClose={() => setPreviewPdf(null)}
        title={previewPdf ? `PDF Preview: ${previewPdf.title}` : "PDF Preview"}
      >
        {previewPdf && (
          <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px", fontSize: "0.85rem", color: "var(--text-secondary)" }}>
              <span>
                Source: <strong>{previewPdf.filename}</strong> · {previewPdf.page_count} pages · {formatBytes(previewPdf.file_size_bytes)}
              </span>
              <a
                href={previewPdf.pdf_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-secondary btn-sm"
              >
                <ExternalLink size={13} />
                <span>Open in Full Browser Tab</span>
              </a>
            </div>

            <div
              style={{
                borderRadius: "var(--radius-sm)",
                border: "1px solid var(--border-color)",
                overflow: "hidden",
                height: "68vh",
                background: "#f1f5f9",
              }}
            >
              <iframe
                src={previewPdf.pdf_url}
                title={`Preview of ${previewPdf.filename}`}
                style={{
                  width: "100%",
                  height: "100%",
                  border: "none",
                }}
              />
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

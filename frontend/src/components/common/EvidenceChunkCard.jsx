import { useState } from "react";
import { ChevronDown, ChevronUp, ExternalLink, FileText } from "lucide-react";
import { getReportPdfUrl } from "../../api/client";

function escapeRegExp(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function renderHighlightedText(text, terms = []) {
  const cleanTerms = Array.from(
    new Set(
      (terms || [])
        .map((t) => (t !== null && t !== undefined ? String(t).trim() : ""))
        .filter((t) => t.length >= 2)
    )
  );

  if (!text || cleanTerms.length === 0) {
    return text || "No text content.";
  }

  const pattern = new RegExp(
    `(${cleanTerms.map(escapeRegExp).join("|")})`,
    "gi"
  );
  const parts = String(text).split(pattern);

  return parts.map((part, idx) =>
    cleanTerms.some((term) => term.toLowerCase() === part.toLowerCase()) ? (
      <mark key={idx} className="evidence-highlight">
        {part}
      </mark>
    ) : (
      part
    )
  );
}

export default function EvidenceChunkCard({
  chunk,
  rank,
  defaultExpanded = false,
  highlightTerms = [],
}) {
  const [expanded, setExpanded] = useState(defaultExpanded);

  if (!chunk) return null;

  const pdfUrl = chunk.source_file
    ? getReportPdfUrl(chunk.source_file, chunk.page_number)
    : null;

  return (
    <article className="chunk-card interactive-card">
      <div className="chunk-card-header">
        <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
          {rank !== undefined && (
            <span className="meta-pill" style={{ fontWeight: 700 }}>
              #{rank}
            </span>
          )}
          <span style={{ display: "inline-flex", alignItems: "center", gap: "6px", fontWeight: 600 }}>
            <FileText size={15} aria-hidden="true" />
            {chunk.source_file || "Unknown report"}
            {chunk.page_number ? ` · Page ${chunk.page_number}` : ""}
          </span>
          {chunk.strategy && (
            <span className="meta-pill">{chunk.strategy}</span>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          {pdfUrl && (
            <a
              href={pdfUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-secondary btn-sm"
            >
              <span>Open Source PDF</span>
              <ExternalLink size={13} />
            </a>
          )}
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setExpanded((prev) => !prev)}
            aria-expanded={expanded}
          >
            <span>{expanded ? "Collapse" : "Expand"}</span>
            {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>
      </div>

      <div className="chunk-meta-row">
        {chunk.chunk_id && (
          <span className="meta-pill">Chunk: {chunk.chunk_id}</span>
        )}
        {chunk.retrieval_method && (
          <span className="meta-pill">{chunk.retrieval_method}</span>
        )}
        {chunk.evidence_score !== null && chunk.evidence_score !== undefined && (
          <span className="meta-pill">Evidence Score: {chunk.evidence_score}</span>
        )}
        {chunk.rrf_score !== null && chunk.rrf_score !== undefined && (
          <span className="meta-pill">RRF: {Number(chunk.rrf_score).toFixed(4)}</span>
        )}
        {chunk.similarity_score !== null && chunk.similarity_score !== undefined && (
          <span className="meta-pill">
            Semantic Sim: {Number(chunk.similarity_score).toFixed(4)}
          </span>
        )}
        {chunk.bm25_score !== null && chunk.bm25_score !== undefined && (
          <span className="meta-pill">
            BM25: {Number(chunk.bm25_score).toFixed(2)}
          </span>
        )}
        {chunk.detected_indicators?.length > 0 && (
          <span className="meta-pill">
            Indicators: {chunk.detected_indicators.join(", ")}
          </span>
        )}
        {chunk.detected_years?.length > 0 && (
          <span className="meta-pill">
            Years: {chunk.detected_years.join(", ")}
          </span>
        )}
        {chunk.detected_status && (
          <span className="meta-pill">Status: {chunk.detected_status}</span>
        )}
      </div>

      {chunk.ranking_reasons?.length > 0 && (
        <div className="chunk-meta-row">
          {chunk.ranking_reasons.map((reason, idx) => (
            <span
              key={idx}
              className="meta-pill"
              style={{ color: "var(--brand-primary)", borderColor: "var(--brand-primary-border)" }}
            >
              {reason}
            </span>
          ))}
        </div>
      )}

      <div className={`chunk-expand-region${expanded ? " is-open" : ""}`}>
        <div className="chunk-expand-inner">
          <pre className="chunk-content-pre">
            {renderHighlightedText(chunk.content, highlightTerms)}
          </pre>
        </div>
      </div>
    </article>
  );
}

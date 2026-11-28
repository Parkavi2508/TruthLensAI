import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Eraser,
  ExternalLink,
  FileCheck2,
  Loader2,
  SearchCheck,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  getExampleClaims,
  getReportPdfUrl,
  verifyClaim,
} from "../api/client";
import EmptyState from "../components/common/EmptyState";
import ErrorBanner from "../components/common/ErrorBanner";
import EvidenceChunkCard from "../components/common/EvidenceChunkCard";
import LoadingSkeleton from "../components/common/LoadingSkeleton";
import VerdictBadge from "../components/common/VerdictBadge";
import VerificationPipeline from "../components/common/VerificationPipeline";
import PageHeader from "../components/layout/PageHeader";
import { useToast } from "../context/ToastContext";
import { useVerification } from "../context/VerificationContext";
import "../styles/verify.css";

function getVerdictCardTone(verdict) {
  const v = String(verdict || "").toUpperCase();
  if (v === "MATCH" || v === "SINGLE-SOURCE MATCH") return "is-match";
  if (v === "MISMATCH" || v === "SINGLE-SOURCE MISMATCH") return "is-mismatch";
  return "is-inconclusive";
}

function formatPercent(val) {
  if (val === null || val === undefined || val === "") return "—";
  return `${val}%`;
}

function formatTimestamp(ts) {
  if (!ts) return "—";
  const d = new Date(ts);
  return Number.isNaN(d.getTime()) ? ts : d.toLocaleString();
}

export default function VerifyClaimPage() {
  const { addToast } = useToast();
  const { latestVerification, setLatestVerification } = useVerification();

  const [claimText, setClaimText] = useState(
    () => latestVerification?.original_claim || ""
  );
  const [validationError, setValidationError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [apiError, setApiError] = useState("");
  const [result, setResult] = useState(() => latestVerification || null);

  // Tracks the active submission claim & requestId so retries reuse the same ID
  const activeSubmissionRef = useRef({ claim: "", requestId: null });

  const [examples, setExamples] = useState([]);
  const [examplesLoading, setExamplesLoading] = useState(true);
  const [examplesError, setExamplesError] = useState("");
  const [showAllExamples, setShowAllExamples] = useState(false);

  useEffect(() => {
    let active = true;
    setExamplesLoading(true);
    setExamplesError("");
    getExampleClaims()
      .then((res) => {
        if (!active) return;
        setExamples(Array.isArray(res.claims) ? res.claims : []);
      })
      .catch((err) => {
        if (!active) return;
        setExamplesError(err.message || "Failed to load sample claims.");
      })
      .finally(() => {
        if (active) setExamplesLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleVerify(e) {
    e.preventDefault();
    const trimmed = claimText.trim();

    if (!trimmed) {
      setValidationError("Please enter a statistical claim before verifying.");
      return;
    }
    if (!/[a-zA-Z0-9]/.test(trimmed)) {
      setValidationError("Claim must contain alphanumeric text.");
      return;
    }

    setValidationError("");
    setApiError("");
    setSubmitting(true);

    // Reuse existing requestId if this is a retry of the same unverified claim; otherwise generate a new UUID
    let submissionRequestId;
    if (activeSubmissionRef.current.claim === trimmed && activeSubmissionRef.current.requestId) {
      submissionRequestId = activeSubmissionRef.current.requestId;
    } else {
      submissionRequestId =
        typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
          ? crypto.randomUUID()
          : `req-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
      activeSubmissionRef.current = { claim: trimmed, requestId: submissionRequestId };
    }

    try {
      const data = await verifyClaim(trimmed, undefined, submissionRequestId);
      setResult(data);
      setLatestVerification(data);
      // Once verified successfully, reset so any subsequent submission of the same claim generates a new record
      activeSubmissionRef.current = { claim: "", requestId: null };
      addToast(`Verification complete: ${data.verdict}`, "success");
    } catch (err) {
      const msg = err.message || "Verification request failed.";
      setApiError(msg);
      addToast(msg, "error");
    } finally {
      setSubmitting(false);
    }
  }

  function handleClear() {
    setClaimText("");
    setValidationError("");
    setApiError("");
    setResult(null);
    activeSubmissionRef.current = { claim: "", requestId: null };
  }

  function handleSelectExample(text) {
    setClaimText(text);
    setValidationError("");
    setApiError("");
    activeSubmissionRef.current = { claim: "", requestId: null };
  }

  const visibleExamples = showAllExamples ? examples : examples.slice(0, 6);
  const parsed = result?.parsed_claim || null;
  const dimVal = result?.dimension_validation || null;
  const crossDoc = result?.cross_document_agreement || null;
  const sources = Array.isArray(result?.source_documents)
    ? result.source_documents
    : [];
  const evidenceChunks = Array.isArray(result?.matched_evidence)
    ? result.matched_evidence
    : [];
  const caveats = Array.isArray(result?.caveats) ? result.caveats : [];
  const hasInsufficientOrUnverifiable =
    result &&
    ["INSUFFICIENT EVIDENCE", "CONFLICTING SOURCES", "UNVERIFIABLE"].includes(
      String(result.verdict || "").toUpperCase()
    );

  return (
    <div className="verify-grid">
      <PageHeader
        title="Verify a Claim"
        subtitle="Check Indian employment & unemployment statistical claims against official PLFS annual reports."
        actions={
          result && (
            <Link to="/evidence" className="btn btn-secondary btn-sm">
              <span>Inspect in Evidence Explorer</span>
              <ArrowRight size={14} />
            </Link>
          )
        }
      />

      {/* Claim Submission Card */}
      <form className="card verify-form-card" onSubmit={handleVerify} noValidate>
        <label htmlFor="claim-input" className="claim-label">
          <span>Statistical Claim</span>
          <span style={{ fontSize: "0.78rem", color: "var(--text-secondary)", fontWeight: 500 }}>
            Include indicator, survey year, geography, population, status &amp; percentage
          </span>
        </label>

        <textarea
          id="claim-input"
          className={`claim-textarea${validationError ? " has-error" : ""}`}
          placeholder="e.g., According to PLFS 2022-23, the Worker Population Ratio for rural persons aged 15 years and above under Current Weekly Status was 54.2%."
          value={claimText}
          onChange={(e) => {
            setClaimText(e.target.value);
            if (validationError) setValidationError("");
          }}
          disabled={submitting}
          aria-invalid={Boolean(validationError)}
          aria-describedby={validationError ? "claim-validation-error" : undefined}
        />

        {validationError && (
          <div id="claim-validation-error" className="validation-hint" role="alert">
            {validationError}
          </div>
        )}

        <div className="verify-actions">
          <div className="verify-actions-buttons">
            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
            >
              {submitting ? (
                <>
                  <Loader2 size={16} className="spin" aria-hidden="true" />
                  <span>Verifying Claim...</span>
                </>
              ) : (
                <>
                  <ShieldCheck size={16} aria-hidden="true" />
                  <span>Verify Claim</span>
                </>
              )}
            </button>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleClear}
              disabled={submitting}
            >
              <Eraser size={15} aria-hidden="true" />
              <span>Clear</span>
            </button>
          </div>

          <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
            Backed by Hybrid FAISS + BM25 + RRF &amp; Cross-Document PLFS Verification
          </span>
        </div>

        {/* Dynamic Sample Claims */}
        <div className="examples-section">
          <div className="examples-header">
            <span className="examples-title">
              <Sparkles size={13} style={{ verticalAlign: "-2px", marginRight: "5px" }} />
              Sample Claims from Official Evaluation Set ({examples.length})
            </span>

            {examples.length > 6 && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setShowAllExamples((prev) => !prev)}
              >
                {showAllExamples
                  ? "Show Fewer"
                  : `Show All ${examples.length} Examples`}
              </button>
            )}
          </div>

          {examplesLoading && <LoadingSkeleton lines={2} />}
          {examplesError && (
            <ErrorBanner title="Could not load sample claims" message={examplesError} />
          )}

          {!examplesLoading && !examplesError && visibleExamples.length > 0 && (
            <div className="examples-list">
              {visibleExamples.map((item) => (
                <button
                  key={item.claim_id}
                  type="button"
                  className="example-chip"
                  disabled={submitting}
                  onClick={() => handleSelectExample(item.claim)}
                >
                  <span className="example-chip-meta">
                    <span>{item.claim_id}</span>
                    <span>{String(item.claim_type || "").replaceAll("_", " ")}</span>
                  </span>
                  <span className="example-chip-text">{item.claim}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </form>

      {/* Interactive Verification Pipeline Stepper */}
      <VerificationPipeline
        status={submitting ? "running" : result ? "complete" : apiError ? "error" : "idle"}
        verdict={result?.verdict}
      />

      {/* API Error */}
      <ErrorBanner title="Verification Error" message={apiError} />

      {/* Loading State */}
      {submitting && (
        <div className="card verify-loading-card" role="status" aria-live="polite">
          <div className="verify-loading-header">
            <Loader2 size={22} className="spin" color="var(--brand-primary)" />
            <div>
              <strong>Running TruthLens AI Verification Pipeline...</strong>
              <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", marginTop: "2px" }}>
                Parsing statistical dimensions, executing hybrid FAISS + BM25 + RRF retrieval, and cross-checking kb1/kb2/kb3.
                The very first request after backend startup may take 20–60 seconds while loading the embedding model and indexes.
              </p>
            </div>
          </div>
          <LoadingSkeleton lines={3} />
        </div>
      )}

      {/* Empty Initial State */}
      {!submitting && !result && !apiError && (
        <EmptyState
          icon={SearchCheck}
          title="Enter a statistical claim to verify"
          description="Submit a claim above or select a sample claim from the official evaluation dataset. TruthLens AI will retrieve supporting PLFS evidence and compare figures across official reports."
        />
      )}

      {/* Verification Result */}
      {!submitting && result && (
        <div className="result-stack">
          {/* 1. Verdict Summary */}
          <section
            className={`card verdict-summary-card ${getVerdictCardTone(result.verdict)}`}
            aria-label="Verification Verdict"
          >
            <div className="verdict-top-row">
              <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
                <VerdictBadge verdict={result.verdict} />
                {result.confidence !== null && result.confidence !== undefined && (
                  <span className="meta-pill">Confidence: {result.confidence}</span>
                )}
              </div>
              <span className="verdict-meta-id">
                ID: {result.verification_id} · {formatTimestamp(result.timestamp)}
              </span>
            </div>

            <div className="claimed-quote">“{result.original_claim}”</div>

            <p style={{ fontSize: "0.96rem", fontWeight: 500 }}>
              {result.explanation || "No explanation returned."}
            </p>

            {hasInsufficientOrUnverifiable && (
              <div className="caveat-box" role="note">
                <strong style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
                  <AlertTriangle size={15} />
                  Abstention / Unconfirmed Statistic
                </strong>
                <p style={{ marginTop: "4px" }}>
                  TruthLens AI did not confirm a matching official figure for all requested claim dimensions and therefore abstained rather than fabricating a statistic.
                </p>
              </div>
            )}

            {caveats.length > 0 && (
              <div className="caveat-box" role="note">
                <strong>Caveats &amp; Notes</strong>
                <ul>
                  {caveats.map((c, idx) => (
                    <li key={idx}>{c}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* Numerical Comparison Strip */}
            <div className="comparison-strip">
              <div className="comparison-metric">
                <div className="comparison-metric-label">Claimed Value</div>
                <div className="comparison-metric-value">
                  {formatPercent(result.claimed_value)}
                </div>
              </div>
              <div className="comparison-metric">
                <div className="comparison-metric-label">Official Value</div>
                <div className="comparison-metric-value">
                  {formatPercent(result.official_value)}
                </div>
              </div>
              <div className="comparison-metric">
                <div className="comparison-metric-label">Absolute Difference</div>
                <div className="comparison-metric-value">
                  {result.comparison?.difference !== null &&
                  result.comparison?.difference !== undefined
                    ? `${result.comparison.difference} pp`
                    : "—"}
                </div>
              </div>
              <div className="comparison-metric">
                <div className="comparison-metric-label">Comparison Status</div>
                <div className="comparison-metric-value" style={{ fontSize: "1.05rem" }}>
                  {result.comparison?.status || "—"}
                </div>
              </div>
              <div className="comparison-metric">
                <div className="comparison-metric-label">Cross-Doc Status</div>
                <div className="comparison-metric-value" style={{ fontSize: "1.05rem" }}>
                  {crossDoc?.status || "—"}
                </div>
              </div>
            </div>
          </section>

          {/* 2. Parsed Claim Dimensions + Dimension Validation */}
          <div className="two-col-grid">
            <section className="card" aria-label="Parsed Claim Dimensions">
              <h2 className="section-heading">Parsed Claim Dimensions</h2>
              <div className="kv-grid">
                <div className="kv-item">
                  <div className="kv-label">Indicator</div>
                  <div className="kv-value">{parsed?.indicator || result.indicator || "—"}</div>
                </div>
                <div className="kv-item">
                  <div className="kv-label">Survey Year</div>
                  <div className="kv-value">{parsed?.year || result.survey_year || "—"}</div>
                </div>
                <div className="kv-item">
                  <div className="kv-label">Geography</div>
                  <div className="kv-value">{parsed?.geography || result.geography || "—"}</div>
                </div>
                <div className="kv-item">
                  <div className="kv-label">Age Group</div>
                  <div className="kv-value">{parsed?.age_group || result.age_group || "—"}</div>
                </div>
                <div className="kv-item">
                  <div className="kv-label">Population</div>
                  <div className="kv-value">{parsed?.population || result.population || "—"}</div>
                </div>
                <div className="kv-item">
                  <div className="kv-label">Statistical Status</div>
                  <div className="kv-value">
                    {parsed?.status || result.statistical_status || "—"}
                  </div>
                </div>
              </div>
            </section>

            <section className="card" aria-label="Dimension Validation">
              <h2 className="section-heading">
                <span>Dimension Validation</span>
                {dimVal && (
                  <span className={`dim-pill ${dimVal.valid ? "is-valid" : "is-mismatch"}`}>
                    {dimVal.valid ? "All Specified Dimensions Valid" : "Dimension Mismatch"}
                  </span>
                )}
              </h2>

              {!dimVal ? (
                <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                  Dimension validation was not executed because no matching official statistical record was available.
                </p>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                  <div>
                    <div className="kv-label" style={{ marginBottom: "6px" }}>
                      Matched Dimensions
                    </div>
                    <div className="dim-badge-list">
                      {dimVal.matched_dimensions?.length > 0 ? (
                        dimVal.matched_dimensions.map((d) => (
                          <span key={d} className="dim-pill is-valid">
                            {d}
                          </span>
                        ))
                      ) : (
                        <span style={{ fontSize: "0.86rem", color: "var(--text-secondary)" }}>None</span>
                      )}
                    </div>
                  </div>

                  {dimVal.not_specified?.length > 0 && (
                    <div>
                      <div className="kv-label" style={{ marginBottom: "6px" }}>
                        Unspecified in Claim
                      </div>
                      <div className="dim-badge-list">
                        {dimVal.not_specified.map((d) => (
                          <span key={d} className="dim-pill is-unspecified">
                            {d}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {dimVal.mismatches?.length > 0 && (
                    <div>
                      <div className="kv-label" style={{ marginBottom: "6px" }}>
                        Mismatched Dimensions
                      </div>
                      <div className="dim-badge-list">
                        {dimVal.mismatches.map((d) => (
                          <span key={d} className="dim-pill is-mismatch">
                            {d}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </section>
          </div>

          {/* 3. Cross-Document Agreement & Source Documents */}
          <section className="card" aria-label="Cross-Document Sources">
            <h2 className="section-heading">
              <span style={{ display: "inline-flex", alignItems: "center", gap: "8px" }}>
                <FileCheck2 size={18} color="var(--brand-primary)" />
                Cross-Document Official Sources
              </span>
              {crossDoc?.message && (
                <span style={{ fontSize: "0.84rem", fontWeight: 500, color: "var(--text-secondary)" }}>
                  {crossDoc.message}
                </span>
              )}
            </h2>

            {sources.length === 0 ? (
              <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                No matching structured statistical records were found across kb1.pdf, kb2.pdf, or kb3.pdf for this claim.
              </p>
            ) : (
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Report</th>
                      <th>PDF Page</th>
                      <th>Indicator</th>
                      <th>Year</th>
                      <th>Status</th>
                      <th>Geography</th>
                      <th>Population</th>
                      <th>Official Value</th>
                      <th>Source PDF</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sources.map((src, idx) => (
                      <tr key={`${src.source_file}-${idx}`}>
                        <td><strong>{src.source_file}</strong></td>
                        <td>{src.page_number ?? "—"}</td>
                        <td>{src.indicator}</td>
                        <td>{src.year}</td>
                        <td>{src.status}</td>
                        <td>{src.geography}</td>
                        <td>{src.population}</td>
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
            )}
          </section>

          {/* 4. Retrieved Evidence Chunks */}
          <section className="card" aria-label="Retrieved Evidence Chunks">
            <h2 className="section-heading">
              <span>Retrieved Evidence Chunks ({evidenceChunks.length})</span>
              <Link to="/evidence" className="btn btn-secondary btn-sm">
                <span>Open Evidence Explorer</span>
                <ArrowRight size={14} />
              </Link>
            </h2>

            {evidenceChunks.length === 0 ? (
              <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                No retrieved text/table chunks were returned.
              </p>
            ) : (
              <div className="evidence-cards-list">
                {(() => {
                  const highlightTerms = [
                    result?.parsed_dimensions?.indicator,
                    result?.parsed_dimensions?.year,
                    result?.parsed_dimensions?.geography,
                    result?.parsed_dimensions?.gender,
                    result?.parsed_dimensions?.status,
                    result?.claimed_value !== null && result?.claimed_value !== undefined
                      ? String(result.claimed_value)
                      : null,
                    result?.official_value !== null && result?.official_value !== undefined
                      ? String(result.official_value)
                      : null,
                  ].filter(Boolean);

                  return evidenceChunks.map((chunk, idx) => (
                    <EvidenceChunkCard
                      key={chunk.chunk_id || idx}
                      chunk={chunk}
                      rank={idx + 1}
                      defaultExpanded={idx === 0}
                      highlightTerms={highlightTerms}
                    />
                  ));
                })()}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

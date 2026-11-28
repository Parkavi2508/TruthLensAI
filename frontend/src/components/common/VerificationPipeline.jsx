import { useState } from "react";
import { Check, Loader2 } from "lucide-react";
import VerdictBadge from "./VerdictBadge";

const PIPELINE_STAGES = [
  {
    id: "submitted",
    title: "Claim Submitted",
    description:
      "Validates input text and sends the claim payload to POST /api/verify.",
  },
  {
    id: "parsing",
    title: "Claim Parsing",
    description:
      "Extracts indicator (LFPR/WPR/UR), survey year, geography, age group, population, status, and claimed percentage via utils.claim_parser.",
  },
  {
    id: "retrieval",
    title: "Hybrid Retrieval",
    description:
      "Combines FAISS cosine vector similarity search and BM25 lexical scoring using Reciprocal Rank Fusion (RRF).",
  },
  {
    id: "processing",
    title: "Evidence Processing",
    description:
      "Deduplicates chunks and applies metadata-aware re-ranking across indicator, year, geography, age group, population, and status.",
  },
  {
    id: "verification",
    title: "Statistical Verification",
    description:
      "Cross-checks structured PLFS tables across kb1.pdf, kb2.pdf, and kb3.pdf, validates dimensions, and compares numerical values.",
  },
  {
    id: "verdict",
    title: "Final Verdict",
    description:
      "Returns the deterministic backend verdict (MATCH, MISMATCH, SINGLE-SOURCE, CONFLICTING, INSUFFICIENT EVIDENCE, or UNVERIFIABLE).",
  },
];

export default function VerificationPipeline({ status = "idle", verdict = null }) {
  const [selectedStageId, setSelectedStageId] = useState("submitted");

  const activeStage =
    PIPELINE_STAGES.find((s) => s.id === selectedStageId) || PIPELINE_STAGES[0];

  const isRunning = status === "running";
  const isComplete = status === "complete";
  const isError = status === "error";

  return (
    <section
      className="card pipeline-card"
      aria-label="Verification Pipeline Overview"
    >
      <div className="pipeline-header">
        <div>
          <h2 style={{ fontSize: "1rem", fontWeight: 700 }}>
            Verification Pipeline Workflow
          </h2>
          <p className="pipeline-note">
            Illustrative 6-stage pipeline executed in a single synchronous backend request (click or focus any stage for details).
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          {isRunning && (
            <span className="meta-pill">
              <Loader2 size={13} className="spin" aria-hidden="true" />
              <span>Executing Pipeline...</span>
            </span>
          )}
          {isComplete && verdict && <VerdictBadge verdict={verdict} />}
          {isError && (
            <span className="verdict-badge is-mismatch">Request Failed</span>
          )}
        </div>
      </div>

      <div className="pipeline-progress-track" aria-hidden="true">
        <div
          className={`pipeline-progress-bar${
            isRunning
              ? " is-running"
              : isComplete
              ? " is-complete"
              : isError
              ? " is-error"
              : ""
          }`}
        />
      </div>

      <div className="pipeline-nodes" role="list">
        {PIPELINE_STAGES.map((stage, idx) => {
          const isSelected = selectedStageId === stage.id;
          const isLast = idx === PIPELINE_STAGES.length - 1;
          return (
            <button
              key={stage.id}
              type="button"
              role="listitem"
              aria-pressed={isSelected}
              onClick={() => setSelectedStageId(stage.id)}
              className={`pipeline-node-btn${isSelected ? " is-selected" : ""}${
                isComplete ? " is-done" : isRunning ? " is-active" : ""
              }`}
            >
              <div className="pipeline-node-top">
                <span className="pipeline-step-badge" aria-hidden="true">
                  {isComplete ? <Check size={13} /> : idx + 1}
                </span>
                {isLast && isComplete && verdict && (
                  <span
                    style={{
                      fontSize: "0.68rem",
                      fontWeight: 700,
                      color: "var(--brand-primary)",
                    }}
                  >
                    {verdict}
                  </span>
                )}
              </div>
              <span className="pipeline-node-title">{stage.title}</span>
            </button>
          );
        })}
      </div>

      <div className="pipeline-node-detail" role="region" aria-live="polite">
        <div>
          <strong>{activeStage.title}:</strong>{" "}
          <span style={{ color: "var(--text-secondary)" }}>
            {activeStage.description}
          </span>
        </div>
      </div>
    </section>
  );
}

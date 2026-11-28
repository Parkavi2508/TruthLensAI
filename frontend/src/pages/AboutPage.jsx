import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowDown,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Cpu,
  Database,
  FileCheck2,
  FileSearch,
  Layers,
  Scale,
  SearchCheck,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import PageHeader from "../components/layout/PageHeader";

const ARCH_STAGES = [
  {
    id: "input",
    title: "1. Claim Input & Normalization",
    subtitle: "Cleans and normalizes natural-language user claims.",
    icon: SearchCheck,
    component: "Input Preprocessor",
    algorithm: "Regex pattern matching, Unicode normalization, whitespace trimming",
    role: "Validates that the input claim contains substantive statistical tokens and extracts potential numeric percentages and time periods before triggering compute.",
    guarantee: "Rejects empty or non-alphanumeric inputs safely at the boundary.",
  },
  {
    id: "decomposition",
    title: "2. Claim Decomposition & Dimension Parsing",
    subtitle: "Deconstructs claims into canonical labor dimensions.",
    icon: Layers,
    component: "Dimension Extraction Engine",
    algorithm: "Rule-based & pattern extraction for PLFS standard attributes",
    role: "Extracts canonical dimensions: Indicator (WPR, LFPR, UR), Survey Year (e.g. 2022-23), Geography (Rural/Urban), Gender/Population (Persons/Male/Female), Activity Status (CWS, UPS, UPSS), and Claimed Value.",
    guarantee: "Maps variations in phrasing to official MoSPI survey terminology.",
  },
  {
    id: "retrieval",
    title: "3. Hybrid Retrieval (FAISS + BM25 + RRF)",
    subtitle: "Combines dense neural embeddings with exact BM25 keyword matching.",
    icon: Database,
    component: "Hybrid Dense-Sparse Retriever",
    algorithm: "SentenceTransformers ('paraphrase-multilingual-MiniLM-L12-v2') + BM25Okapi + Reciprocal Rank Fusion (k=60)",
    role: "Searches thousands of indexed text and table chunks across all three official PLFS annual reports. RRF merges semantic dense scores with exact keyword lexical matches to eliminate false negatives.",
    guarantee: "Zero web searching; all retrieval operates over offline official PDFs.",
  },
  {
    id: "evidence",
    title: "4. Multi-Report Corroboration",
    subtitle: "Cross-checks facts across kb1.pdf, kb2.pdf, and kb3.pdf.",
    icon: FileSearch,
    component: "Evidence Corroboration Engine",
    algorithm: "Multi-document dimensional alignment and table index lookup",
    role: "Extracts matching official figures from each individual report. Verifies whether figures are corroborated across multiple consecutive survey rounds (such as 2021-22, 2022-23, 2023-24).",
    guarantee: "Tracks physical PDF page numbers and source filenames for exact auditability.",
  },
  {
    id: "verification",
    title: "5. Statistical Verification & Tolerance Checks",
    subtitle: "Compares claimed percentages against official figures.",
    icon: Scale,
    component: "Statistical Comparator",
    algorithm: "Exact delta comparison with floating-point tolerance (±0.05)",
    role: "Evaluates claimed values against official values. Validates that every extracted dimension (e.g. Rural vs Urban, CWS vs UPS) matches official survey definitions.",
    guarantee: "Never rounds or adjusts official numbers; detects mismatches even at 0.1% differences.",
  },
  {
    id: "verdict",
    title: "6. Citation Validation & Final Verdict",
    subtitle: "Emits verifiable structured verdict JSON.",
    icon: ShieldCheck,
    component: "Citation & Reliability Validator",
    algorithm: "Strict consistency verification and abstention logic",
    role: "Issues final verdict: MATCH, MISMATCH, or INSUFFICIENT EVIDENCE. Generates a clear explanation, dimensions breakdown, and citation anchors for immediate user verification.",
    guarantee: "Evidence-Based Verification with Abstention: TruthLens AI grounds claim verification in retrieved official evidence and abstains when the available evidence is insufficient, ambiguous, or unverified.",
  },
];

export default function AboutPage() {
  const [activeStageId, setActiveStageId] = useState("retrieval");
  const activeStage = ARCH_STAGES.find((s) => s.id === activeStageId) || ARCH_STAGES[0];

  return (
    <div>
      <PageHeader
        title="About TruthLens AI"
        subtitle="Architecture, methodology, and design of the official Indian employment statistics fact-checker."
      />

      <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
        {/* Mission & Purpose */}
        <div className="card interactive-card">
          <div style={{ display: "flex", alignItems: "flex-start", gap: "16px" }}>
            <div
              style={{
                width: "44px",
                height: "44px",
                borderRadius: "10px",
                background: "var(--brand-primary)",
                color: "#fee3c5",
                display: "grid",
                placeItems: "center",
                flexShrink: 0,
              }}
            >
              <ShieldCheck size={24} />
            </div>
            <div>
              <h2 style={{ fontSize: "1.1rem", fontWeight: 700, margin: "0 0 6px 0" }}>
                TruthLens AI Mission
              </h2>
              <p style={{ fontSize: "0.92rem", color: "var(--text-secondary)", lineHeight: 1.55, margin: 0 }}>
                TruthLens AI is an automated, citation-grounded verification system designed to fact-check statistical employment and unemployment claims in India. Rather than relying on generic web queries or prone-to-hallucination language models, TruthLens AI grounds every single claim directly in official annual reports published by the <strong>Ministry of Statistics and Programme Implementation (MoSPI)</strong> under the <strong>Periodic Labour Force Survey (PLFS)</strong>.
              </p>
            </div>
          </div>
        </div>

        {/* Interactive Architecture Flow */}
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "18px", flexWrap: "wrap", gap: "10px" }}>
            <div>
              <h2 style={{ fontSize: "1.05rem", fontWeight: 700, margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
                <Cpu size={18} color="var(--brand-primary)" />
                <span>Interactive Verification Architecture</span>
              </h2>
              <p style={{ fontSize: "0.84rem", color: "var(--text-secondary)", margin: "3px 0 0 0" }}>
                Click any pipeline stage below to inspect its algorithms, inputs, and reliability guarantees.
              </p>
            </div>
            <span className="meta-pill" style={{ background: "var(--bg-secondary)", fontWeight: 600 }}>
              6-Stage Pipeline
            </span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "minmax(280px, 1fr) minmax(320px, 1.2fr)", gap: "24px", alignItems: "start" }}>
            {/* Flow Buttons */}
            <div className="arch-flow">
              {ARCH_STAGES.map((stg, idx) => {
                const Icon = stg.icon;
                const isSelected = activeStageId === stg.id;
                return (
                  <div key={stg.id} style={{ width: "100%", display: "flex", flexDirection: "column", alignItems: "center" }}>
                    <button
                      type="button"
                      className={`arch-node-btn ${isSelected ? "is-active" : ""}`}
                      onClick={() => setActiveStageId(stg.id)}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: "12px", minWidth: 0 }}>
                        <Icon size={18} />
                        <span style={{ fontSize: "0.88rem", textAlign: "left" }}>
                          {stg.title}
                        </span>
                      </div>
                      <ArrowRight size={14} style={{ opacity: isSelected ? 1 : 0.4 }} />
                    </button>
                    {idx < ARCH_STAGES.length - 1 && (
                      <div className="arch-arrow" style={{ padding: "4px 0" }}>
                        <ArrowDown size={14} />
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Active Stage Detailed Inspector */}
            <div
              className="card"
              style={{
                background: "var(--bg-secondary)",
                border: "1.5px solid var(--brand-primary)",
                padding: "20px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "12px" }}>
                {(() => {
                  const Icon = activeStage.icon;
                  return <Icon size={22} color="var(--brand-primary)" />;
                })()}
                <h3 style={{ fontSize: "1.05rem", fontWeight: 700, margin: 0 }}>
                  {activeStage.title}
                </h3>
              </div>

              <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)", marginBottom: "16px", lineHeight: 1.5 }}>
                {activeStage.subtitle}
              </p>

              <div style={{ display: "flex", flexDirection: "column", gap: "12px", fontSize: "0.86rem" }}>
                <div className="meta-pill" style={{ padding: "8px 12px" }}>
                  <strong>Component:</strong> {activeStage.component}
                </div>
                <div className="meta-pill" style={{ padding: "8px 12px" }}>
                  <strong>Implementation:</strong> {activeStage.algorithm}
                </div>
                <div style={{ padding: "12px", background: "var(--bg-card)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)" }}>
                  <strong style={{ display: "block", color: "var(--text-primary)", marginBottom: "4px" }}>
                    Execution Role:
                  </strong>
                  <span style={{ color: "var(--text-secondary)", lineHeight: 1.5 }}>
                    {activeStage.role}
                  </span>
                </div>
                <div style={{ padding: "12px", background: "var(--brand-primary-soft)", borderRadius: "var(--radius-sm)", border: "1px solid rgba(130,25,58,0.2)" }}>
                  <strong style={{ display: "block", color: "var(--brand-primary)", marginBottom: "4px" }}>
                    Reliability &amp; Safety Guarantee:
                  </strong>
                  <span style={{ color: "var(--text-primary)", lineHeight: 1.5 }}>
                    {activeStage.guarantee}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Methodological Principles */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "16px" }}>
          <div className="card interactive-card">
            <h3 style={{ fontSize: "0.95rem", fontWeight: 700, margin: "0 0 8px 0", display: "flex", alignItems: "center", gap: "8px" }}>
              <Scale size={16} color="var(--brand-primary)" />
              <span>Strict Dimensional Alignment</span>
            </h3>
            <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", margin: 0, lineHeight: 1.5 }}>
              A claim specifying <em>Rural WPR (CWS)</em> is never conflated with <em>Urban WPR</em> or <em>Usual Principal Status (UPS)</em>. All dimensional boundaries are strictly preserved during verification.
            </p>
          </div>

          <div className="card interactive-card">
            <h3 style={{ fontSize: "0.95rem", fontWeight: 700, margin: "0 0 8px 0", display: "flex", alignItems: "center", gap: "8px" }}>
              <ShieldCheck size={16} color="var(--brand-primary)" />
              <span>Zero-Fabrication Abstention</span>
            </h3>
            <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", margin: 0, lineHeight: 1.5 }}>
              If official reports do not provide explicit statistical support for a claimed combination of year and metric, TruthLens AI abstains with <strong>INSUFFICIENT EVIDENCE</strong> rather than inventing numbers.
            </p>
          </div>

          <div className="card interactive-card">
            <h3 style={{ fontSize: "0.95rem", fontWeight: 700, margin: "0 0 8px 0", display: "flex", alignItems: "center", gap: "8px" }}>
              <BookOpen size={16} color="var(--brand-primary)" />
              <span>Physical PDF Page Anchoring</span>
            </h3>
            <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", margin: 0, lineHeight: 1.5 }}>
              Every retrieved record cites the exact physical PDF page number and provides deep links directly into official report PDFs for immediate human verification.
            </p>
          </div>
        </div>

        {/* Technology Stack */}
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, margin: "0 0 14px 0" }}>
            Technology &amp; Architectural Stack
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "12px", fontSize: "0.85rem" }}>
            <div className="meta-pill" style={{ padding: "10px" }}>
              <strong>Python Backend:</strong> Flask REST API
            </div>
            <div className="meta-pill" style={{ padding: "10px" }}>
              <strong>Vector Index:</strong> FAISS IndexFlatIP
            </div>
            <div className="meta-pill" style={{ padding: "10px" }}>
              <strong>Embeddings:</strong> paraphrase-multilingual-MiniLM-L12-v2
            </div>
            <div className="meta-pill" style={{ padding: "10px" }}>
              <strong>Sparse Retrieval:</strong> BM25Okapi + RRF
            </div>
            <div className="meta-pill" style={{ padding: "10px" }}>
              <strong>PDF Engine:</strong> PyMuPDF (fitz)
            </div>
            <div className="meta-pill" style={{ padding: "10px" }}>
              <strong>Audit Database:</strong> SQLite 3
            </div>
            <div className="meta-pill" style={{ padding: "10px" }}>
              <strong>Frontend UI:</strong> React 18 + Vite
            </div>
            <div className="meta-pill" style={{ padding: "10px" }}>
              <strong>Design Tokens:</strong> Bisque &amp; Atlas Red
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

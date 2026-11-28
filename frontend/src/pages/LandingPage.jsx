import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Cpu,
  Database,
  FileCheck2,
  Layers,
  Lock,
  Menu,
  Scale,
  SearchCheck,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  X,
} from "lucide-react";
import { getDashboard } from "../api/client";
import AnimatedNumber from "../components/common/AnimatedNumber";
import "../styles/landing.css";

const FEATURES = [
  {
    icon: Database,
    title: "Hybrid Dense & Lexical Retrieval",
    description:
      "SentenceTransformers ('paraphrase-multilingual-MiniLM-L12-v2') dense vector embeddings paired with BM25Okapi keyword search, unified using Reciprocal Rank Fusion (RRF, k=60) for complete multi-page document coverage.",
    badge: "FAISS + BM25 + RRF",
  },
  {
    icon: BookOpen,
    title: "Official Government Ground Truth",
    description:
      "Verified exclusively against authoritative annual reports published by the Ministry of Statistics and Programme Implementation (MoSPI) under the Periodic Labour Force Survey (PLFS).",
    badge: "Official MoSPI PLFS",
  },
  {
    icon: Scale,
    title: "Multi-Report Cross-Corroboration",
    description:
      "Cross-examines claims across consecutive survey years (kb1.pdf, kb2.pdf, kb3.pdf). Automatically detects year or geography discrepancies while verifying multi-year statistical consistency.",
    badge: "KB1 + KB2 + KB3",
  },
  {
    icon: FileCheck2,
    title: "Physical PDF Page-Level Citations",
    description:
      "Every fact-checked verdict returns the exact physical PDF page number and provides deep links into the source reports for instant, verifiable, citation-grounded audit trails.",
    badge: "Page-Anchored Audit",
  },
];

const HOW_IT_WORKS_STEPS = [
  {
    num: "01",
    title: "Submit Statistical Claim",
    desc: "Input a natural language employment statement (e.g. 'In PLFS 2022-23, rural WPR was 54.2% under CWS').",
  },
  {
    num: "02",
    title: "Dimension Decomposition",
    desc: "The parser deconstructs the claim into canonical labor dimensions: Indicator, Survey Year, Geography, Demographics, and Activity Status.",
  },
  {
    num: "03",
    title: "Multi-Report Hybrid Retrieval",
    desc: "FAISS vector search and BM25 index retrieve relevant text and table chunks across all three official PLFS annual reports.",
  },
  {
    num: "04",
    title: "Citation Grounding & Verdict",
    desc: "TruthLens AI verifies figures against ground-truth tables, emitting MATCH, MISMATCH, or INSUFFICIENT EVIDENCE with cited PDF page anchors.",
  },
];

const TECH_STACK = [
  { name: "React 19 & Vite 6", role: "Frontend UI & Routing", icon: Cpu },
  { name: "Python 3.13 & Flask", role: "Backend REST API Engine", icon: Database },
  { name: "SentenceTransformers", role: "Dense Semantic Embeddings", icon: Sparkles },
  { name: "FAISS Vector Index", role: "High-Performance Dense Search", icon: Layers },
  { name: "BM25Okapi", role: "Sparse Exact-Keyword Retrieval", icon: SearchCheck },
  { name: "SQLite 3", role: "Immutable Audit Log Storage", icon: Lock },
  { name: "PyMuPDF (fitz)", role: "PDF Extraction & Page Anchoring", icon: BookOpen },
  { name: "Recharts", role: "Interactive Statistical Visualizations", icon: TrendingUp },
];

export default function LandingPage() {
  const [dashboardData, setDashboardData] = useState(null);
  const [isScrolled, setIsScrolled] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    getDashboard()
      .then((res) => {
        if (res?.ok) setDashboardData(res);
      })
      .catch(() => {
        // Fallback silently if backend is loading
      });
  }, []);

  useEffect(() => {
    function handleScroll() {
      setIsScrolled(window.scrollY > 12);
    }
    handleScroll();
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  function handleAnchorClick(e, sectionId) {
    e.preventDefault();
    setMobileMenuOpen(false);
    const el = document.getElementById(sectionId);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  const corpus = dashboardData?.corpus || {};
  const reportsCount = corpus.source_reports_count || 3;
  const chunksCount = corpus.indexed_chunks_count || 6438;
  const evidenceCount = corpus.structured_evidence_count || 1080;
  const yearsCount = (corpus.available_years || []).length || 7;

  return (
    <div className="landing-container">
      {/* Ambient Radial Glow */}
      <div className="landing-ambient-glow" aria-hidden="true" />

      {/* Fixed Top Navigation */}
      <header className={`landing-nav${isScrolled ? " is-scrolled" : ""}`}>
        <div className="landing-nav-inner">
          <Link to="/" className="landing-brand" onClick={() => setMobileMenuOpen(false)}>
            <div className="landing-brand-logo">
              <ShieldCheck size={22} />
            </div>
            <span className="landing-brand-title">TruthLens AI</span>
          </Link>

          <nav className="landing-nav-links" aria-label="Main Navigation">
            <a
              href="#features"
              className="landing-nav-link"
              onClick={(e) => handleAnchorClick(e, "features")}
            >
              Features
            </a>
            <a
              href="#how-it-works"
              className="landing-nav-link"
              onClick={(e) => handleAnchorClick(e, "how-it-works")}
            >
              How It Works
            </a>
            <a
              href="#technology"
              className="landing-nav-link"
              onClick={(e) => handleAnchorClick(e, "technology")}
            >
              Technology
            </a>
            <Link to="/evidence" className="landing-nav-link">
              Evidence Explorer
            </Link>
            <Link to="/about" className="landing-nav-link">
              Methodology
            </Link>
          </nav>

          <div className="landing-nav-actions">
            <Link to="/dashboard" className="btn btn-secondary btn-sm landing-nav-dashboard">
              <span>Dashboard</span>
            </Link>
            <Link
              to="/verify"
              className="btn-hero-primary"
              style={{ padding: "8px 16px", fontSize: "0.86rem" }}
            >
              <span>Start Verification</span>
              <ArrowRight size={14} />
            </Link>
            <button
              type="button"
              className="landing-mobile-toggle"
              aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
              aria-expanded={mobileMenuOpen}
              onClick={() => setMobileMenuOpen((prev) => !prev)}
            >
              {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <nav className="landing-mobile-drawer" aria-label="Mobile Navigation">
            <a
              href="#features"
              className="landing-mobile-link"
              onClick={(e) => handleAnchorClick(e, "features")}
            >
              Features
            </a>
            <a
              href="#how-it-works"
              className="landing-mobile-link"
              onClick={(e) => handleAnchorClick(e, "how-it-works")}
            >
              How It Works
            </a>
            <a
              href="#technology"
              className="landing-mobile-link"
              onClick={(e) => handleAnchorClick(e, "technology")}
            >
              Technology
            </a>
            <Link
              to="/evidence"
              className="landing-mobile-link"
              onClick={() => setMobileMenuOpen(false)}
            >
              Evidence Explorer
            </Link>
            <Link
              to="/about"
              className="landing-mobile-link"
              onClick={() => setMobileMenuOpen(false)}
            >
              Methodology
            </Link>
            <Link
              to="/dashboard"
              className="landing-mobile-link"
              onClick={() => setMobileMenuOpen(false)}
            >
              Analytics Dashboard
            </Link>
          </nav>
        )}
      </header>

      {/* Hero Section */}
      <main>
        <section className="landing-hero">
          <div className="hero-pill">
            <Sparkles size={14} />
            <span>Official MoSPI PLFS Statistical Fact-Checking Engine</span>
          </div>

          <h1 className="hero-title">
            Verify Facts. <br />
            <span className="hero-title-accent">Trust Evidence.</span>
          </h1>

          <p className="hero-subtitle">
            TruthLens AI rigorously fact-checks Indian employment and unemployment statistical claims against official published annual reports from the Ministry of Statistics and Programme Implementation (MoSPI). Citation-grounded to physical report pages with transparent abstention on unverified claims.
          </p>

          <div className="hero-ctas">
            <Link to="/verify" className="btn-hero-primary">
              <SearchCheck size={18} />
              <span>Start Verification</span>
              <ArrowRight size={16} />
            </Link>
            <Link to="/dashboard" className="btn-hero-secondary">
              <TrendingUp size={18} />
              <span>Explore Dashboard</span>
            </Link>
          </div>

          <div className="hero-trust-row">
            <div className="hero-trust-item">
              <CheckCircle2 size={16} color="var(--brand-primary)" />
              <span>Physical Page-Level Citation Grounding</span>
            </div>
            <div className="hero-trust-item">
              <CheckCircle2 size={16} color="var(--brand-primary)" />
              <span>Official MoSPI Reports (kb1, kb2, kb3)</span>
            </div>
            <div className="hero-trust-item">
              <CheckCircle2 size={16} color="var(--brand-primary)" />
              <span>Multi-Report Corroboration</span>
            </div>
            <div className="hero-trust-item">
              <CheckCircle2 size={16} color="var(--brand-primary)" />
              <span>Deterministic Float Precision (±0.05%)</span>
            </div>
          </div>
        </section>

        {/* Live Corpus Stats Ticker */}
        <section className="landing-stats-bar" aria-label="Official Corpus Statistics">
          <div className="stats-grid">
            <div className="stat-item">
              <span className="stat-val">
                <AnimatedNumber value={reportsCount} />
              </span>
              <span className="stat-lbl">Official Source Reports (PLFS)</span>
            </div>
            <div className="stat-item">
              <span className="stat-val stat-val-dark">
                <AnimatedNumber value={chunksCount} />
              </span>
              <span className="stat-lbl">Indexed Semantic Chunks</span>
            </div>
            <div className="stat-item">
              <span className="stat-val stat-val-burgundy">
                <AnimatedNumber value={evidenceCount} />
              </span>
              <span className="stat-lbl">Structured Fact Records</span>
            </div>
            <div className="stat-item">
              <span className="stat-val stat-val-dark">
                <AnimatedNumber value={yearsCount} />
              </span>
              <span className="stat-lbl">Survey Rounds (2017-18 to 2023-24)</span>
            </div>
          </div>
        </section>

        {/* Key Features Section */}
        <section id="features" className="features-section">
          <div className="section-header">
            <span className="section-tag">Core Architecture</span>
            <h2 className="section-heading-lg">Rigorous Verification by Design</h2>
            <p className="section-description">
              Standard AI chatbots fabricate statistical figures when queried about complex macroeconomic indicators. TruthLens AI anchors every claim in published government tables.
            </p>
          </div>

          <div className="features-grid">
            {FEATURES.map((feat) => {
              const Icon = feat.icon;
              return (
                <div key={feat.title} className="feature-card">
                  <div className="feature-icon-box">
                    <Icon size={24} />
                  </div>
                  <div>
                    <h3 className="feature-title">{feat.title}</h3>
                    <span
                      style={{
                        display: "inline-block",
                        fontSize: "0.72rem",
                        fontWeight: 700,
                        textTransform: "uppercase",
                        color: "var(--brand-primary)",
                        letterSpacing: "0.05em",
                        margin: "4px 0 10px 0",
                      }}
                    >
                      {feat.badge}
                    </span>
                    <p className="feature-desc">{feat.description}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* How It Works Section */}
        <section id="how-it-works" className="how-it-works-section">
          <div className="section-header">
            <span className="section-tag">Step-by-Step Flow</span>
            <h2 className="section-heading-lg">How TruthLens AI Operates</h2>
            <p className="section-description">
              A transparent, deterministic verification pipeline transforming natural language claims into reproducible mathematical comparisons.
            </p>
          </div>

          <div className="steps-grid">
            {HOW_IT_WORKS_STEPS.map((step) => (
              <div key={step.num} className="step-card">
                <div className="step-num-badge">{step.num}</div>
                <h3 className="step-title">{step.title}</h3>
                <p className="step-desc">{step.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Technology Stack Section */}
        <section id="technology" className="tech-section">
          <div className="section-header">
            <span className="section-tag">Engineering</span>
            <h2 className="section-heading-lg">Enterprise Technology Stack</h2>
            <p className="section-description">
              Engineered with proven open-source retrieval, indexing, and visualization libraries.
            </p>
          </div>

          <div className="tech-grid">
            {TECH_STACK.map((tech) => {
              const Icon = tech.icon;
              return (
                <div key={tech.name} className="tech-card">
                  <div className="tech-icon-box">
                    <Icon size={20} />
                  </div>
                  <div>
                    <div className="tech-name">{tech.name}</div>
                    <div className="tech-role">{tech.role}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* CTA Banner Section */}
        <section className="cta-banner-section">
          <div className="cta-banner-card">
            <h2 className="cta-banner-title">
              Ready to Audit an Employment Claim?
            </h2>
            <p className="cta-banner-desc">
              Test your claims against published MoSPI PLFS reports or inspect official labor indicators across 7 consecutive survey rounds.
            </p>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "14px", justifyContent: "center" }}>
              <Link to="/verify" className="btn-hero-primary">
                <SearchCheck size={18} />
                <span>Verify a Claim Now</span>
                <ArrowRight size={16} />
              </Link>
              <Link to="/dashboard" className="btn-hero-secondary">
                <TrendingUp size={18} />
                <span>View Live Dashboard</span>
              </Link>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="landing-footer">
        <div className="footer-content">
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "8px" }}>
              <div className="landing-brand-logo" style={{ width: "32px", height: "32px" }}>
                <ShieldCheck size={18} />
              </div>
              <strong style={{ fontSize: "1.1rem", color: "var(--brand-primary)" }}>TruthLens AI</strong>
            </div>
            <p className="footer-brand-desc">
              Automated fact-checking system designed to cross-check Indian employment statistics against official Periodic Labour Force Survey (PLFS) annual reports published by the Ministry of Statistics and Programme Implementation (MoSPI), Government of India.
            </p>
          </div>

          <div>
            <div className="footer-heading">Navigation</div>
            <div className="footer-links">
              <Link to="/verify" className="footer-link">Verify a Claim</Link>
              <Link to="/dashboard" className="footer-link">Analytics Dashboard</Link>
              <Link to="/evidence" className="footer-link">Evidence Explorer</Link>
              <Link to="/history" className="footer-link">Audit History</Link>
              <Link to="/reports" className="footer-link">Official Report Library</Link>
            </div>
          </div>

          <div>
            <div className="footer-heading">Ground Truth Corpus</div>
            <div className="footer-links">
              <span className="footer-link" style={{ cursor: "default" }}>kb1.pdf (PLFS 2023-24 PIB Summary)</span>
              <span className="footer-link" style={{ cursor: "default" }}>kb2.pdf (PLFS 2022-23 Annual Report)</span>
              <span className="footer-link" style={{ cursor: "default" }}>kb3.pdf (PLFS 2023-24 Annual Report)</span>
              <Link to="/about" className="footer-link">Methodology &amp; Architecture</Link>
            </div>
          </div>
        </div>

        <div className="footer-bottom">
          <span>TruthLens AI · CAT1-100 MoSPI PLFS Fact-Checking System</span>
          <span>Citation-Grounded · Zero Unsupported Statistics</span>
        </div>
      </footer>
    </div>
  );
}

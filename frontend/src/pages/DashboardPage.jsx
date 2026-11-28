import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Calendar,
  CheckCircle2,
  Database,
  ExternalLink,
  FileSearch,
  FileText,
  Layers,
  PieChart as PieIcon,
  RefreshCw,
  SearchCheck,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getDashboard } from "../api/client";
import AnimatedNumber from "../components/common/AnimatedNumber";
import EmptyState from "../components/common/EmptyState";
import ErrorBanner from "../components/common/ErrorBanner";
import LoadingSkeleton from "../components/common/LoadingSkeleton";
import StatCard from "../components/common/StatCard";
import VerdictBadge from "../components/common/VerdictBadge";
import PageHeader from "../components/layout/PageHeader";

const VERDICT_COLORS = {
  MATCH: "#15803d",
  "SINGLE-SOURCE MATCH": "#15803d",
  MISMATCH: "#82193a",
  "SINGLE-SOURCE MISMATCH": "#82193a",
  "INSUFFICIENT EVIDENCE": "#b45309",
  UNVERIFIABLE: "#6e545d",
  OTHER: "#a83256",
};

// Coordinated tooltip for Recharts matching Bisque + Atlas Red identity
function DarkTooltip({ active, payload, label }) {
  if (active && payload && payload.length) {
    return (
      <div
        style={{
          background: "#ffffff",
          border: "1px solid var(--border-color)",
          borderRadius: "8px",
          padding: "10px 14px",
          color: "var(--text-primary)",
          boxShadow: "0 8px 24px rgba(50, 18, 31, 0.12)",
          fontSize: "0.84rem",
        }}
      >
        {label && <div style={{ fontWeight: 700, marginBottom: "4px" }}>{label}</div>}
        {payload.map((entry, index) => (
          <div
            key={`tooltip-${index}`}
            style={{
              display: "flex",
              alignItems: "center",
              gap: "8px",
              color: entry.color || "var(--brand-primary)",
            }}
          >
            <span
              style={{
                width: "8px",
                height: "8px",
                borderRadius: "50%",
                backgroundColor: entry.color || "var(--brand-primary)",
              }}
            />
            <span style={{ color: "var(--text-secondary)" }}>{entry.name}:</span>
            <strong style={{ color: "var(--text-primary)" }}>{entry.value}</strong>
          </div>
        ))}
      </div>
    );
  }
  return null;
}

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showDemoData, setShowDemoData] = useState(false);

  async function loadData() {
    setLoading(true);
    setError("");
    try {
      const res = await getDashboard();
      setData(res);
      if ((res?.verifications?.total_verified || 0) === 0) {
        setShowDemoData(true);
      }
    } catch (err) {
      setError(err.message || "Failed to load dashboard metrics.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const corpus = data?.corpus || {};
  const verifications = data?.verifications || {};
  const verdictCounts = verifications?.verdict_counts || {};
  const totalVerifications = verifications?.total_verified || 0;
  const activityTimeline = verifications?.activity_timeline || [];

  // 1. Donut data: verdict distribution
  const verdictData = Object.entries(verdictCounts)
    .filter(([, count]) => count > 0)
    .map(([verdict, count]) => ({
      name: verdict,
      value: count,
      color: VERDICT_COLORS[verdict] || VERDICT_COLORS.OTHER,
    }));

  const DEMO_VERDICT_DATA = [
    { name: "MATCH", value: 14, color: "#15803d" },
    { name: "MISMATCH", value: 6, color: "#82193a" },
    { name: "INSUFFICIENT EVIDENCE", value: 4, color: "#b45309" },
  ];

  const DEMO_ACTIVITY_TIMELINE = [
    { date: "Day 1", count: 2 },
    { date: "Day 2", count: 4 },
    { date: "Day 3", count: 3 },
    { date: "Day 4", count: 7 },
    { date: "Day 5", count: 5 },
    { date: "Day 6", count: 8 },
  ];

  const isDisplayingDemo = showDemoData && verdictData.length === 0;
  const activeVerdictData = isDisplayingDemo ? DEMO_VERDICT_DATA : verdictData;
  const activeTimeline = isDisplayingDemo && activityTimeline.length === 0 ? DEMO_ACTIVITY_TIMELINE : activityTimeline;

  // 2. Bar data: evidence by year
  const evidenceByYearData = Object.entries(corpus.evidence_by_year || {}).map(
    ([year, count]) => ({
      year,
      records: count,
    })
  );

  // 3. Source distribution data across KB1, KB2, KB3
  const sourceReportsData = (corpus.source_reports_summary || []).map((r) => {
    const shortName = r.filename.replace(".pdf", "").toUpperCase();
    return {
      name: `${shortName}`,
      fullName: r.title,
      chunks: r.indexed_chunks_count,
      records: r.structured_records_count,
    };
  });

  return (
    <div>
      <PageHeader
        title="Verification & Corpus Analytics"
        subtitle="Real-time empirical metrics across official MoSPI PLFS reports, FAISS vector indexes, and verified labor claims."
        actions={
          <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
            {totalVerifications > 0 && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setShowDemoData(!showDemoData)}
              >
                {showDemoData ? "Switch to Live Data" : "View Demo Baseline"}
              </button>
            )}
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={loadData}
              disabled={loading}
              title="Refresh dashboard metrics"
            >
              <RefreshCw size={14} className={loading ? "spin" : ""} />
              <span>Refresh</span>
            </button>
            <Link to="/verify" className="btn btn-primary btn-sm">
              <SearchCheck size={15} />
              <span>Verify Claim</span>
            </Link>
          </div>
        }
      />

      <ErrorBanner title="Dashboard Error" message={error} />

      {isDisplayingDemo && (
        <div
          style={{
            background: "var(--status-inconclusive-bg)",
            border: "1.5px solid var(--status-inconclusive-border)",
            borderRadius: "var(--radius-sm)",
            padding: "12px 18px",
            marginBottom: "20px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            flexWrap: "wrap",
            gap: "12px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <span className="badge badge-inconclusive" style={{ fontWeight: 800 }}>DEMO DATA</span>
            <span style={{ fontSize: "0.88rem", fontWeight: 600, color: "var(--status-inconclusive-text)" }}>
              Showing illustrative demonstration chart data. Zero live claims have been verified yet in this instance. Run a claim on the Verify page to record actual audit data.
            </span>
          </div>
          <Link to="/verify" className="btn btn-primary btn-sm">
            Run Live Verification
          </Link>
        </div>
      )}

      {/* 5 KPI Cards Grid — visible across loading, populated, and empty states */}
      <div className="kpi-grid" style={{ marginBottom: "24px" }}>
        <StatCard
          label="Official Reports"
          value={corpus.source_reports_count ?? 0}
          note="kb1.pdf, kb2.pdf, kb3.pdf (MoSPI PLFS)"
          icon={BookOpen}
          loading={loading}
        />
        <StatCard
          label="Indexed Evidence Chunks"
          value={corpus.indexed_chunks_count ?? 0}
          note="FAISS FlatIP + BM25 Index"
          icon={Database}
          loading={loading}
        />
        <StatCard
          label="Structured Evidence Records"
          value={corpus.structured_evidence_count ?? 0}
          note="Verified PLFS Table Facts"
          icon={Layers}
          loading={loading}
        />
        <StatCard
          label="Claims Verified"
          value={totalVerifications}
          note="Persisted in SQLite History"
          icon={ShieldCheck}
          loading={loading}
        />
        <StatCard
          label="Survey Coverage"
          value={(corpus.available_years || []).length}
          note={
            (corpus.available_years || []).length > 0
              ? `${corpus.available_years[0]} to ${corpus.available_years[corpus.available_years.length - 1]}`
              : "Annual PLFS Survey Years"
          }
          icon={Calendar}
          loading={loading}
        />
      </div>

      {loading && (
        <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
          <LoadingSkeleton lines={4} />
          <LoadingSkeleton lines={6} />
        </div>
      )}

      {!loading && data && (
        <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>

          {/* Row 1: Donut (Verdict Distribution) & Line (Activity Timeline) */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))", gap: "22px" }}>
            {/* Chart 1: Verdict Distribution Donut */}
            <div className="card interactive-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
                <div>
                  <h2 style={{ fontSize: "1.05rem", fontWeight: 700, margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
                    <PieIcon size={18} color="var(--brand-primary)" />
                    <span>Verdict Distribution</span>
                  </h2>
                  <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                    Empirical verification outcomes across claims
                  </span>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                  {isDisplayingDemo && (
                    <span className="badge badge-inconclusive" style={{ fontSize: "0.72rem" }}>
                      DEMO DATA
                    </span>
                  )}
                  <span className="meta-pill" style={{ background: "var(--bg-secondary)", fontWeight: 700 }}>
                    {isDisplayingDemo ? "Illustrative" : `${totalVerifications} Audited`}
                  </span>
                </div>
              </div>

              {activeVerdictData.length === 0 ? (
                <EmptyState
                  icon={Activity}
                  title="No verifications logged yet"
                  description="Run a verification on the Verify Claim page to plot empirical verdict outcomes."
                  action={
                    <Link to="/verify" className="btn btn-primary btn-sm">
                      Run Sample Verification
                    </Link>
                  }
                />
              ) : (
                <div style={{ width: "100%", height: "260px" }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={activeVerdictData}
                        cx="50%"
                        cy="50%"
                        innerRadius={65}
                        outerRadius={95}
                        paddingAngle={4}
                        dataKey="value"
                      >
                        {activeVerdictData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip content={<DarkTooltip />} />
                      <Legend
                        verticalAlign="bottom"
                        wrapperStyle={{ fontSize: "0.82rem", paddingTop: "10px" }}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* Chart 2: Verification Activity Timeline Line Chart */}
            <div className="card interactive-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
                <div>
                  <h2 style={{ fontSize: "1.05rem", fontWeight: 700, margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
                    <TrendingUp size={18} color="var(--brand-primary)" />
                    <span>Verification Activity Over Time</span>
                  </h2>
                  <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                    Daily audit verification throughput
                  </span>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                  {isDisplayingDemo && (
                    <span className="badge badge-inconclusive" style={{ fontSize: "0.72rem" }}>
                      DEMO DATA
                    </span>
                  )}
                  <span className="meta-pill" style={{ background: "var(--bg-secondary)" }}>
                    {isDisplayingDemo ? "Illustrative Timeline" : "Daily Timeline"}
                  </span>
                </div>
              </div>

              {activeTimeline.length === 0 ? (
                <EmptyState
                  icon={TrendingUp}
                  title="No timeline history logged"
                  description="As statistical claims are audited, daily activity trends will plot dynamically."
                  action={
                    <Link to="/verify" className="btn btn-secondary btn-sm">
                      Verify First Claim
                    </Link>
                  }
                />
              ) : (
                <div style={{ width: "100%", height: "280px" }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart
                      data={activeTimeline}
                      margin={{ top: 10, right: 20, left: 6, bottom: 20 }}
                    >
                      <defs>
                        <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#82193a" stopOpacity={0.35} />
                          <stop offset="95%" stopColor="#82193a" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#ebd6c9" />
                      <XAxis
                        dataKey="date"
                        stroke="var(--text-secondary)"
                        fontSize={11}
                        tickLine={false}
                        label={{ value: "Date", position: "insideBottom", offset: -12, fontSize: 11, fill: "var(--text-secondary)" }}
                      />
                      <YAxis
                        stroke="var(--text-secondary)"
                        fontSize={11}
                        tickLine={false}
                        allowDecimals={false}
                        label={{ value: "Claims", angle: -90, position: "insideLeft", offset: 4, fontSize: 11, fill: "var(--text-secondary)" }}
                      />
                      <Tooltip content={<DarkTooltip />} />
                      <Legend
                        verticalAlign="top"
                        align="right"
                        wrapperStyle={{ fontSize: "0.8rem", paddingBottom: "6px" }}
                      />
                      <Area
                        type="monotone"
                        dataKey="count"
                        name="Verifications"
                        stroke="#82193a"
                        strokeWidth={2.5}
                        fillOpacity={1}
                        fill="url(#colorCount)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>

          {/* Row 2: Evidence by Survey Year & Source Distribution across KB1, KB2, KB3 */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))", gap: "22px" }}>
            {/* Chart 3: Evidence Distribution by Survey Year */}
            <div className="card interactive-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
                <div>
                  <h2 style={{ fontSize: "1.05rem", fontWeight: 700, margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
                    <Calendar size={18} color="var(--brand-primary)" />
                    <span>PLFS Evidence Distribution by Survey Year</span>
                  </h2>
                  <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                    1,080 structured records across 7 annual survey rounds
                  </span>
                </div>
                <span className="meta-pill" style={{ background: "var(--bg-secondary)" }}>
                  2017–18 to 2023–24
                </span>
              </div>

              {evidenceByYearData.length === 0 ? (
                <EmptyState
                  icon={Calendar}
                  title="No survey year distribution available"
                  description="Structured evidence records grouped by PLFS survey year will appear here once indexed."
                />
              ) : (
                <div style={{ width: "100%", height: "280px" }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={evidenceByYearData}
                      margin={{ top: 10, right: 20, left: 6, bottom: 20 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#ebd6c9" />
                      <XAxis
                        dataKey="year"
                        stroke="var(--text-secondary)"
                        fontSize={11}
                        tickLine={false}
                        label={{ value: "Survey Year", position: "insideBottom", offset: -12, fontSize: 11, fill: "var(--text-secondary)" }}
                      />
                      <YAxis
                        stroke="var(--text-secondary)"
                        fontSize={11}
                        tickLine={false}
                        label={{ value: "Records", angle: -90, position: "insideLeft", offset: 4, fontSize: 11, fill: "var(--text-secondary)" }}
                      />
                      <Tooltip content={<DarkTooltip />} />
                      <Legend
                        verticalAlign="top"
                        align="right"
                        wrapperStyle={{ fontSize: "0.8rem", paddingBottom: "6px" }}
                      />
                      <Bar
                        dataKey="records"
                        name="Fact Records"
                        fill="#a83256"
                        radius={[4, 4, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* Chart 4: Source Distribution across KB1, KB2, KB3 */}
            <div className="card interactive-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
                <div>
                  <h2 style={{ fontSize: "1.05rem", fontWeight: 700, margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
                    <Database size={18} color="var(--brand-primary)" />
                    <span>Corpus Distribution Across KB1, KB2, &amp; KB3</span>
                  </h2>
                  <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                    Indexed vector chunks vs structured statistical records
                  </span>
                </div>
                <span className="meta-pill" style={{ background: "var(--bg-secondary)" }}>
                  3 Official Reports
                </span>
              </div>

              {sourceReportsData.length === 0 ? (
                <EmptyState
                  icon={Database}
                  title="No source report distribution available"
                  description="Indexed chunk and structured record counts per official report will appear here."
                />
              ) : (
                <div style={{ width: "100%", height: "280px" }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={sourceReportsData}
                      margin={{ top: 10, right: 20, left: 6, bottom: 20 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#ebd6c9" />
                      <XAxis
                        dataKey="name"
                        stroke="var(--text-secondary)"
                        fontSize={11}
                        tickLine={false}
                        label={{ value: "Official Report", position: "insideBottom", offset: -12, fontSize: 11, fill: "var(--text-secondary)" }}
                      />
                      <YAxis
                        stroke="var(--text-secondary)"
                        fontSize={11}
                        tickLine={false}
                        label={{ value: "Count", angle: -90, position: "insideLeft", offset: 4, fontSize: 11, fill: "var(--text-secondary)" }}
                      />
                      <Tooltip content={<DarkTooltip />} />
                      <Legend
                        verticalAlign="top"
                        align="right"
                        wrapperStyle={{ fontSize: "0.8rem", paddingBottom: "6px" }}
                      />
                      <Bar
                        dataKey="chunks"
                        name="Indexed Chunks"
                        fill="#82193a"
                        radius={[4, 4, 0, 0]}
                      />
                      <Bar
                        dataKey="records"
                        name="Fact Records"
                        fill="#c27838"
                        radius={[4, 4, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>

          {/* Quick Actions & Corpus Dimensions Breakdown */}
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            <h2 style={{ fontSize: "1.05rem", fontWeight: 700, margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
              <Layers size={18} color="var(--brand-primary)" />
              <span>Official Labor Survey Dimensions &amp; Methodology</span>
            </h2>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "14px" }}>
              <div style={{ background: "var(--bg-secondary)", padding: "14px", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)" }}>
                <strong style={{ fontSize: "0.82rem", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--brand-primary)", display: "block", marginBottom: "6px" }}>
                  Indicators Tracked
                </strong>
                <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", lineHeight: 1.5, margin: 0 }}>
                  <strong>WPR</strong> (Worker Population Ratio), <strong>LFPR</strong> (Labour Force Participation Rate), and <strong>UR</strong> (Unemployment Rate) across age groups (15+ and all ages).
                </p>
              </div>

              <div style={{ background: "var(--bg-secondary)", padding: "14px", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)" }}>
                <strong style={{ fontSize: "0.82rem", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--brand-primary)", display: "block", marginBottom: "6px" }}>
                  Activity Statuses
                </strong>
                <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", lineHeight: 1.5, margin: 0 }}>
                  <strong>CWS</strong> (Current Weekly Status, 7-day recall) and <strong>Usual Status</strong> (Principal and Subsidiary Activity over 365 days). Never conflated during validation.
                </p>
              </div>

              <div style={{ background: "var(--bg-secondary)", padding: "14px", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)" }}>
                <strong style={{ fontSize: "0.82rem", textTransform: "uppercase", letterSpacing: "0.04em", color: "var(--brand-primary)", display: "block", marginBottom: "6px" }}>
                  Official Ground Truth Reports
                </strong>
                <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", lineHeight: 1.5, margin: 0 }}>
                  <strong>kb1.pdf</strong> (PIB 2023-24 Summary), <strong>kb2.pdf</strong> (PLFS 2022-23 Annual Report), and <strong>kb3.pdf</strong> (PLFS 2023-24 Annual Report).
                </p>
              </div>
            </div>

            <div style={{ display: "flex", flexWrap: "wrap", gap: "10px", borderTop: "1px solid var(--border-color)", paddingTop: "14px" }}>
              <Link to="/evidence" className="btn btn-secondary btn-sm">
                <FileSearch size={14} />
                <span>Evidence &amp; Cross-Report Comparison</span>
              </Link>
              <Link to="/reports" className="btn btn-secondary btn-sm">
                <BookOpen size={14} />
                <span>Browse Report Library (PDFs)</span>
              </Link>
              <Link to="/history" className="btn btn-secondary btn-sm">
                <Activity size={14} />
                <span>Audit History Log</span>
              </Link>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

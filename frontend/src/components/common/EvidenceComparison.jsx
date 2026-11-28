import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ExternalLink,
  Layers,
  RefreshCw,
  Scale,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getEvidence, getReportPdfUrl } from "../../api/client";

// Coordinated tooltip for comparison chart
function ComparisonTooltip({ active, payload, label }) {
  if (active && payload && payload.length) {
    return (
      <div
        style={{
          background: "#ffffff",
          border: "1px solid var(--border-color)",
          borderRadius: "8px",
          padding: "10px 14px",
          color: "var(--text-primary)",
          boxShadow: "0 6px 20px rgba(50, 18, 31, 0.12)",
          fontSize: "0.84rem",
        }}
      >
        <div style={{ fontWeight: 700, marginBottom: "4px" }}>Report: {label}</div>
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
            <strong style={{ color: "var(--text-primary)" }}>{entry.value}%</strong>
          </div>
        ))}
      </div>
    );
  }
  return null;
}

export default function EvidenceComparison() {
  const [indicator, setIndicator] = useState("WPR");
  const [year, setYear] = useState("2022-23");
  const [status, setStatus] = useState("cws");
  const [geography, setGeography] = useState("rural");
  const [gender, setGender] = useState("person");

  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadComparisonData() {
    setLoading(true);
    setError("");
    try {
      // Query evidence with current dimensional filters across all source files
      const res = await getEvidence({
        indicator,
        year,
        status,
        geography,
        gender,
        limit: 50,
      });
      setRecords(res.records || []);
    } catch (err) {
      setError(err.message || "Failed to load comparison records.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadComparisonData();
  }, [indicator, year, status, geography, gender]);

  // Group records by source file (kb1.pdf, kb2.pdf, kb3.pdf)
  const reportSources = useMemo(() => {
    const map = {
      "kb1.pdf": null,
      "kb2.pdf": null,
      "kb3.pdf": null,
    };
    records.forEach((rec) => {
      const src = rec.source_file;
      if (src && map[src] === null) {
        map[src] = rec;
      }
    });
    return map;
  }, [records]);

  // Determine agreement across available reports
  const availableReports = Object.entries(reportSources).filter(([, rec]) => rec !== null);
  const values = availableReports.map(([, rec]) => rec.value).filter((v) => v !== null && v !== undefined);

  let agreementStatus = "NO_DATA";
  let agreementMessage = "No matching records found across KB1, KB2, or KB3 for these dimensions.";
  let agreementColor = "var(--text-secondary)";

  if (values.length > 1) {
    const firstVal = values[0];
    const allMatch = values.every((v) => Math.abs(v - firstVal) <= 0.05);
    if (allMatch) {
      agreementStatus = "CORROBORATED";
      agreementMessage = `Full Multi-Report Corroboration: All ${values.length} reports agree on ${firstVal}% (within ±0.05% tolerance).`;
      agreementColor = "var(--status-match-text)";
    } else {
      agreementStatus = "DISCREPANCY";
      agreementMessage = `Discrepancy detected between official reports for this year and dimension.`;
      agreementColor = "var(--status-mismatch-text)";
    }
  } else if (values.length === 1) {
    agreementStatus = "SINGLE_SOURCE";
    agreementMessage = `Reported in single publication (${availableReports[0][0]}: ${values[0]}%). Other reports did not publish this exact round table.`;
    agreementColor = "var(--brand-primary)";
  }

  // Chart data comparing reported values
  const chartData = [
    {
      report: "kb1.pdf",
      label: "KB1 (PIB Summary)",
      value: reportSources["kb1.pdf"]?.value ?? null,
      page: reportSources["kb1.pdf"]?.page_number,
    },
    {
      report: "kb2.pdf",
      label: "KB2 (2022-23 Report)",
      value: reportSources["kb2.pdf"]?.value ?? null,
      page: reportSources["kb2.pdf"]?.page_number,
    },
    {
      report: "kb3.pdf",
      label: "KB3 (2023-24 Report)",
      value: reportSources["kb3.pdf"]?.value ?? null,
      page: reportSources["kb3.pdf"]?.page_number,
    },
  ].filter((d) => d.value !== null);

  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
      {/* Title & Controls */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "14px" }}>
        <div>
          <h2 style={{ fontSize: "1.1rem", fontWeight: 700, margin: 0, display: "flex", alignItems: "center", gap: "8px" }}>
            <Scale size={20} color="var(--brand-primary)" />
            <span>Cross-Report Evidence Corroboration (KB1 vs KB2 vs KB3)</span>
          </h2>
          <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", marginTop: "4px" }}>
            Empirically compares published statistical figures across MoSPI annual PLFS reports with cited physical PDF pages.
          </p>
        </div>

        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={loadComparisonData}
          disabled={loading}
          title="Refresh comparison"
        >
          <RefreshCw size={14} className={loading ? "spin" : ""} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Dimensional Filter Strip */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
          gap: "12px",
          background: "var(--bg-secondary)",
          padding: "14px",
          borderRadius: "var(--radius-sm)",
          border: "1px solid var(--border-color)",
        }}
      >
        <div className="filter-field">
          <label>Indicator</label>
          <select
            className="input-control"
            value={indicator}
            onChange={(e) => setIndicator(e.target.value)}
          >
            <option value="WPR">WPR (Worker Population Ratio)</option>
            <option value="LFPR">LFPR (Labour Force Part. Rate)</option>
            <option value="UR">UR (Unemployment Rate)</option>
          </select>
        </div>

        <div className="filter-field">
          <label>Survey Year</label>
          <select
            className="input-control"
            value={year}
            onChange={(e) => setYear(e.target.value)}
          >
            <option value="2022-23">PLFS 2022–23</option>
            <option value="2021-22">PLFS 2021–22</option>
            <option value="2023-24">PLFS 2023–24</option>
            <option value="2020-21">PLFS 2020–21</option>
            <option value="2019-20">PLFS 2019–20</option>
            <option value="2018-19">PLFS 2018–19</option>
            <option value="2017-18">PLFS 2017–18</option>
          </select>
        </div>

        <div className="filter-field">
          <label>Activity Status</label>
          <select
            className="input-control"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="cws">CWS (Current Weekly Status)</option>
            <option value="usual status">Usual Status (ps+ss)</option>
          </select>
        </div>

        <div className="filter-field">
          <label>Geography</label>
          <select
            className="input-control"
            value={geography}
            onChange={(e) => setGeography(e.target.value)}
          >
            <option value="rural">Rural</option>
            <option value="urban">Urban</option>
            <option value="total">All India / Total</option>
          </select>
        </div>

        <div className="filter-field">
          <label>Gender / Population</label>
          <select
            className="input-control"
            value={gender}
            onChange={(e) => setGender(e.target.value)}
          >
            <option value="person">Persons (Total)</option>
            <option value="male">Male</option>
            <option value="female">Female</option>
          </select>
        </div>
      </div>

      {/* Corroboration Verdict Banner */}
      <div
        style={{
          padding: "12px 16px",
          borderRadius: "var(--radius-sm)",
          background:
            agreementStatus === "CORROBORATED"
              ? "var(--status-match-bg)"
              : agreementStatus === "DISCREPANCY"
              ? "var(--status-mismatch-bg)"
              : "var(--brand-primary-soft)",
          border: `1px solid ${
            agreementStatus === "CORROBORATED"
              ? "var(--status-match-border)"
              : agreementStatus === "DISCREPANCY"
              ? "var(--status-mismatch-border)"
              : "var(--brand-primary-border)"
          }`,
          display: "flex",
          alignItems: "center",
          gap: "12px",
        }}
      >
        {agreementStatus === "CORROBORATED" ? (
          <CheckCircle2 size={20} color="var(--status-match-text)" />
        ) : (
          <AlertCircle size={20} color={agreementColor} />
        )}
        <div style={{ fontSize: "0.92rem", fontWeight: 600, color: agreementColor }}>
          {agreementMessage}
        </div>
      </div>

      {/* 3-Column Report Inspection Grid */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "16px" }}>
        {["kb1.pdf", "kb2.pdf", "kb3.pdf"].map((filename) => {
          const rec = reportSources[filename];
          const title =
            filename === "kb1.pdf"
              ? "KB1: PIB Annual Summary (2023-24)"
              : filename === "kb2.pdf"
              ? "KB2: PLFS 2022-23 Annual Report"
              : "KB3: PLFS 2023-24 Annual Report";

          return (
            <div
              key={filename}
              className="card"
              style={{
                background: "var(--bg-secondary)",
                border: rec ? "1.5px solid var(--border-strong)" : "1px dashed var(--border-color)",
                padding: "18px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                gap: "14px",
              }}
            >
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                  <span className="meta-pill" style={{ background: "var(--bg-card)", fontWeight: 700, color: "var(--brand-primary)" }}>
                    {filename}
                  </span>
                  {rec ? (
                    <span className="badge badge-match" style={{ fontSize: "0.74rem" }}>
                      Reported
                    </span>
                  ) : (
                    <span className="badge badge-inconclusive" style={{ fontSize: "0.74rem" }}>
                      Not in Report
                    </span>
                  )}
                </div>

                <h3 style={{ fontSize: "0.92rem", fontWeight: 700, margin: "0 0 10px 0", lineHeight: 1.3 }}>
                  {title}
                </h3>

                {rec ? (
                  <div style={{ display: "flex", flexDirection: "column", gap: "6px", fontSize: "0.84rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                      <span style={{ color: "var(--text-secondary)" }}>Official Value:</span>
                      <strong style={{ fontSize: "1.35rem", color: "#ffffff", fontFamily: "var(--font-display)" }}>
                        {rec.value}%
                      </strong>
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span style={{ color: "var(--text-secondary)" }}>Physical PDF Page:</span>
                      <strong>Page {rec.page_number ?? "—"}</strong>
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span style={{ color: "var(--text-secondary)" }}>Activity Status:</span>
                      <span style={{ textTransform: "uppercase" }}>{rec.status}</span>
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span style={{ color: "var(--text-secondary)" }}>Geography / Demographic:</span>
                      <span style={{ textTransform: "capitalize" }}>{rec.geography} · {rec.gender || rec.population}</span>
                    </div>
                  </div>
                ) : (
                  <p style={{ fontSize: "0.84rem", color: "var(--text-secondary)", lineHeight: 1.5 }}>
                    This specific year round ({year}) was not published in this report volume (it covers different PLFS survey cycles).
                  </p>
                )}
              </div>

              {rec && rec.page_number && (
                <a
                  href={getReportPdfUrl(filename, rec.page_number)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-primary btn-sm"
                  style={{ alignSelf: "flex-start", marginTop: "6px" }}
                >
                  <ExternalLink size={13} />
                  <span>Verify Page {rec.page_number} PDF</span>
                </a>
              )}
            </div>
          );
        })}
      </div>

      {/* Recharts Bar Comparison Chart */}
      {chartData.length > 0 && (
        <div style={{ borderTop: "1px solid var(--border-color)", paddingTop: "18px" }}>
          <h3 style={{ fontSize: "0.95rem", fontWeight: 700, marginBottom: "12px", display: "flex", alignItems: "center", gap: "8px" }}>
            <TrendingUp size={16} color="var(--brand-primary)" />
            <span>Report Comparison: {indicator} {year} ({geography.toUpperCase()} {gender.toUpperCase()})</span>
          </h3>

          <div style={{ width: "100%", height: "200px" }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#ebd6c9" />
                <XAxis dataKey="label" stroke="var(--text-secondary)" fontSize={11} tickLine={false} />
                <YAxis stroke="var(--text-secondary)" fontSize={11} tickLine={false} domain={[0, "auto"]} />
                <Tooltip content={<ComparisonTooltip />} />
                <Bar dataKey="value" name="Official Percentage (%)" fill="#82193a" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}

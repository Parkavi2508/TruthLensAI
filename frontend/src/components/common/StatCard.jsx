import AnimatedNumber from "./AnimatedNumber";

export default function StatCard({
  label,
  title,
  value,
  note,
  subtitle,
  icon: Icon,
  loading = false,
}) {
  const displayLabel = label ?? title ?? "Metric";
  const displayNote = note ?? subtitle;
  const isNum = typeof value === "number" && Number.isFinite(value);

  return (
    <div className="stat-card interactive-card">
      <div className="stat-card-top">
        <span className="stat-card-label">{displayLabel}</span>
        {Icon && (
          <span className="stat-card-icon" aria-hidden="true">
            <Icon size={17} />
          </span>
        )}
      </div>
      <div className="stat-card-value">
        {loading ? (
          <span className="stat-card-loading" aria-label="Loading metric">
            —
          </span>
        ) : isNum ? (
          <AnimatedNumber value={value} />
        ) : (
          value ?? "—"
        )}
      </div>
      {displayNote && <div className="stat-card-note">{displayNote}</div>}
    </div>
  );
}

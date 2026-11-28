export default function LoadingSkeleton({ lines = 4 }) {
  return (
    <div className="card" aria-busy="true" aria-label="Loading content">
      <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        {Array.from({ length: lines }).map((_, idx) => (
          <div
            key={idx}
            className="skeleton-line"
            style={{ width: idx === lines - 1 ? "68%" : "100%" }}
          />
        ))}
      </div>
    </div>
  );
}

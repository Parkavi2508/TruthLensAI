import { AlertCircle } from "lucide-react";

export default function ErrorBanner({ title = "Request Error", message, onRetry }) {
  if (!message) return null;
  return (
    <div className="error-banner" role="alert">
      <div style={{ display: "flex", gap: "10px", alignItems: "flex-start" }}>
        <AlertCircle size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
        <div>
          <strong style={{ display: "block", fontSize: "0.92rem" }}>
            {title}
          </strong>
          <span style={{ fontSize: "0.88rem" }}>{message}</span>
        </div>
      </div>
      {onRetry && (
        <button type="button" className="btn btn-secondary btn-sm" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

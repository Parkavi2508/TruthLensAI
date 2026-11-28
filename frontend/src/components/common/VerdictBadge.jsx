import {
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  XCircle,
} from "lucide-react";

function classifyVerdict(verdict) {
  const normalized = String(verdict || "").toUpperCase();
  if (normalized === "MATCH" || normalized === "SINGLE-SOURCE MATCH") {
    return { variant: "match", Icon: CheckCircle2 };
  }
  if (normalized === "MISMATCH" || normalized === "SINGLE-SOURCE MISMATCH") {
    return { variant: "mismatch", Icon: XCircle };
  }
  if (
    normalized === "INSUFFICIENT EVIDENCE" ||
    normalized === "CONFLICTING SOURCES" ||
    normalized === "UNVERIFIABLE"
  ) {
    return { variant: "inconclusive", Icon: AlertTriangle };
  }
  return { variant: "neutral", Icon: HelpCircle };
}

export default function VerdictBadge({ verdict }) {
  const { variant, Icon } = classifyVerdict(verdict);
  return (
    <span className={`verdict-badge is-${variant}`}>
      <Icon size={14} aria-hidden="true" />
      <span>{verdict || "UNKNOWN"}</span>
    </span>
  );
}

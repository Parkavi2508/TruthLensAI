import { Inbox } from "lucide-react";

export default function EmptyState({
  title = "No data available",
  description,
  icon: Icon = Inbox,
  action,
}) {
  return (
    <div className="empty-state">
      <div className="empty-state-icon" aria-hidden="true">
        <Icon size={22} />
      </div>
      <h3>{title}</h3>
      {description && <p>{description}</p>}
      {action && <div style={{ marginTop: "6px" }}>{action}</div>}
    </div>
  );
}

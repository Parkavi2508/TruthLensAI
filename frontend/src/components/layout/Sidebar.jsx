import { NavLink } from "react-router-dom";
import {
  BookOpen,
  ChevronLeft,
  ChevronRight,
  FileSearch,
  History,
  Info,
  LayoutDashboard,
  ShieldCheck,
} from "lucide-react";

export const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/verify", label: "Verify a Claim", icon: ShieldCheck },
  { to: "/evidence", label: "Evidence & Comparison", icon: FileSearch },
  { to: "/history", label: "Verification History", icon: History },
  { to: "/reports", label: "Report Library", icon: BookOpen },
  { to: "/about", label: "About TruthLens AI", icon: Info },
];

export default function Sidebar({ collapsed, onToggleCollapse, onCloseMobile }) {
  return (
    <aside className="sidebar" aria-label="Primary Navigation">
      <div className="sidebar-header">
        <NavLink to="/" className="brand-link" onClick={onCloseMobile}>
          <span className="brand-mark" aria-hidden="true">
            <ShieldCheck size={20} />
          </span>
          <span className="brand-text">
            <span className="brand-name">TruthLens AI</span>
            <span className="brand-tagline">PLFS Claim Verification</span>
          </span>
        </NavLink>

        <button
          type="button"
          className="sidebar-collapse-btn"
          onClick={onToggleCollapse}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      <nav className="sidebar-nav">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={onCloseMobile}
            className={({ isActive }) =>
              `nav-item${isActive ? " active" : ""}`
            }
            title={collapsed ? label : undefined}
          >
            <Icon size={19} aria-hidden="true" />
            <span className="nav-label">{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer" style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
        <NavLink
          to="/"
          onClick={onCloseMobile}
          className="sidebar-footer-text"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            color: "var(--brand-primary)",
            textDecoration: "none",
            fontWeight: 600,
          }}
        >
          <span>← Back to Landing</span>
        </NavLink>
        <span className="sidebar-footer-text" style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
          Official MoSPI / PLFS Corpus
        </span>
      </div>
    </aside>
  );
}

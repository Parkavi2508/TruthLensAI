import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ChevronRight, Menu, ShieldCheck } from "lucide-react";
import { getHealth } from "../../api/client";
import { NAV_ITEMS } from "./Sidebar";

export default function TopBar({ onOpenMobile }) {
  const { pathname } = useLocation();
  const [health, setHealth] = useState({ state: "checking", label: "Checking API..." });

  useEffect(() => {
    let active = true;
    getHealth()
      .then((res) => {
        if (!active) return;
        setHealth({
          state: res.ok ? "healthy" : "error",
          label: res.ok ? "Backend Online" : "Backend Unavailable",
        });
      })
      .catch(() => {
        if (!active) return;
        setHealth({ state: "error", label: "Backend Offline" });
      });
    return () => {
      active = false;
    };
  }, [pathname]);

  const currentNav =
    NAV_ITEMS.find((item) =>
      item.end ? pathname === item.to : pathname.startsWith(item.to)
    ) || NAV_ITEMS[0];

  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          type="button"
          className="mobile-menu-btn"
          onClick={onOpenMobile}
          aria-label="Open navigation menu"
        >
          <Menu size={18} />
        </button>

        <nav className="breadcrumbs" aria-label="Breadcrumb">
          <Link to="/">TruthLens AI</Link>
          <ChevronRight size={14} aria-hidden="true" />
          <strong>{currentNav.label}</strong>
        </nav>
      </div>

      <div className="topbar-right">
        <span
          className={`health-pill is-${health.state}`}
          title="Flask Backend API Connection"
        >
          <span className="health-dot" aria-hidden="true" />
          <span>{health.label}</span>
        </span>

        {pathname !== "/verify" && (
          <Link to="/verify" className="btn btn-primary btn-sm">
            <ShieldCheck size={15} />
            <span>Verify Claim</span>
          </Link>
        )}
      </div>
    </header>
  );
}

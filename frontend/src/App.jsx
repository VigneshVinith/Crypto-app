import { useState } from "react";
import "./index.css";
import Dashboard from "./pages/Dashboard";
import Analytics from "./pages/Analytics";
import Strategy from "./pages/Strategy";
import History from "./pages/History";

const PAGES = [
  { id: "dashboard", label: "Dashboard",  icon: "◈" },
  { id: "history",   label: "History",    icon: "◇" },
  { id: "analytics", label: "Analytics",  icon: "◉" },
  { id: "strategy",  label: "Strategy",   icon: "▶" },
];

export default function App() {
  const [page, setPage] = useState("dashboard");

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-mark">⬡ CryptoLens</div>
          <div className="logo-sub">Market Analytics</div>
        </div>
        {PAGES.map(p => (
          <div
            key={p.id}
            className={`nav-item ${page === p.id ? "active" : ""}`}
            onClick={() => setPage(p.id)}
          >
            <span className="nav-icon">{p.icon}</span>
            {p.label}
          </div>
        ))}
        <div style={{ marginTop: "auto", padding: "16px 24px", borderTop: "1px solid var(--border)" }}>
          <div style={{ fontSize: 11, color: "var(--muted)", lineHeight: 1.6 }}>
            <div>FastAPI · SQLAlchemy</div>
            <div>Pandas · APScheduler</div>
            <div style={{ marginTop: 8, color: "var(--accent)", fontFamily: "var(--mono)" }}>v1.0.0</div>
          </div>
        </div>
      </aside>

      <main className="main">
        {page === "dashboard" && <Dashboard />}
        {page === "history"   && <History />}
        {page === "analytics" && <Analytics />}
        {page === "strategy"  && <Strategy />}
      </main>
    </div>
  );
}

import { useState, useEffect } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { getMarkets, getHistory } from "../api";

const SYMBOLS_DEFAULT = ["BTC", "ETH", "SOL", "BNB", "XRP"];

export default function History() {
  const [symbols, setSymbols] = useState([]);
  const [selected, setSelected] = useState("BTC");
  const [limit, setLimit] = useState(50);
  const [history, setHistory] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getMarkets().then(m => setSymbols(m.map(x => x.symbol))).catch(() => setSymbols(SYMBOLS_DEFAULT));
  }, []);

  useEffect(() => {
    if (!selected) return;
    setLoading(true);
    getHistory(selected, limit)
      .then(r => setHistory(r))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [selected, limit]);

  const points = history?.data ?? [];
  const minP = points.length ? Math.min(...points.map(p => p.price_usd)) : 0;
  const maxP = points.length ? Math.max(...points.map(p => p.price_usd)) : 0;

  const formatTs = (ts) => {
    const d = new Date(ts);
    return `${d.getHours()}:${String(d.getMinutes()).padStart(2, "0")}`;
  };

  const CustomTooltip = ({ active, payload }) => {
    if (!active || !payload?.length) return null;
    const pt = payload[0].payload;
    return (
      <div style={{
        background: "var(--surface)", border: "1px solid var(--border-hi)",
        borderRadius: 6, padding: "8px 12px", fontSize: 12,
      }}>
        <div style={{ color: "var(--muted)", marginBottom: 4 }}>{new Date(pt.timestamp).toLocaleString()}</div>
        <div style={{ color: "var(--accent)", fontFamily: "var(--mono)" }}>
          ${pt.price_usd.toLocaleString("en-US", { maximumFractionDigits: 4 })}
        </div>
        <div style={{ color: "var(--blue)", fontFamily: "var(--mono)", marginTop: 2 }}>
          Vol: ${(pt.volume_24h / 1e9).toFixed(2)}B
        </div>
      </div>
    );
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Price History</h1>
        <p className="page-subtitle">Historical snapshots per asset</p>
      </div>

      <div className="controls">
        <span className="label">Asset:</span>
        <select className="select" value={selected} onChange={e => setSelected(e.target.value)}>
          {(symbols.length ? symbols : SYMBOLS_DEFAULT).map(s => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <span className="label">Last:</span>
        {[20, 50, 100].map(n => (
          <button
            key={n}
            className={`btn btn-ghost ${limit === n ? "active" : ""}`}
            onClick={() => setLimit(n)}
            style={{ padding: "6px 14px", fontSize: 12 }}
          >
            {n}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="loading">Loading history…</div>
      ) : points.length === 0 ? (
        <div className="empty">No history data available.</div>
      ) : (
        <>
          <div className="stat-grid" style={{ marginBottom: 20 }}>
            <div className="stat-card">
              <div className="stat-label">Current Price</div>
              <div className="stat-value" style={{ fontSize: 18 }}>
                ${points[points.length - 1]?.price_usd.toLocaleString("en-US", { maximumFractionDigits: 4 })}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Period High</div>
              <div className="stat-value" style={{ fontSize: 18, color: "var(--accent)" }}>
                ${maxP.toLocaleString("en-US", { maximumFractionDigits: 4 })}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Period Low</div>
              <div className="stat-value" style={{ fontSize: 18, color: "var(--red)" }}>
                ${minP.toLocaleString("en-US", { maximumFractionDigits: 4 })}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Data Points</div>
              <div className="stat-value">{points.length}</div>
              <div className="stat-sub">snapshots</div>
            </div>
          </div>

          <div className="card">
            <div className="card-title">{selected} Price History</div>
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={points} margin={{ top: 4, right: 16, bottom: 4, left: 0 }}>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="timestamp"
                  tickFormatter={formatTs}
                  tick={{ fill: "var(--muted)", fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                  interval="preserveStartEnd"
                />
                <YAxis
                  domain={["auto", "auto"]}
                  tick={{ fill: "var(--muted)", fontSize: 10 }}
                  axisLine={false}
                  tickLine={false}
                  width={70}
                  tickFormatter={v =>
                    v >= 1000 ? `$${(v / 1000).toFixed(1)}K` : `$${v.toFixed(2)}`
                  }
                />
                <Tooltip content={<CustomTooltip />} />
                <Line
                  type="monotone"
                  dataKey="price_usd"
                  stroke="var(--accent)"
                  strokeWidth={2}
                  dot={false}
                  activeDot={{ r: 4, fill: "var(--accent)" }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </div>
  );
}

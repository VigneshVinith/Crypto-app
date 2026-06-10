import { useState, useEffect } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  Cell, ReferenceLine,
} from "recharts";
import { getAnalytics } from "../api";

const WINDOWS = [1, 3, 7, 14, 30];

function MomentumBar({ score }) {
  const pct = Math.min(Math.max((score - 0.9) / 0.2 * 100, 0), 100);
  const color = score >= 1 ? "var(--accent)" : "var(--red)";
  return (
    <div className="momentum-bar">
      <div className="mbar-bg">
        <div className="mbar-fill" style={{ width: `${pct}%`, background: color }} />
      </div>
      <span style={{ fontFamily: "var(--mono)", fontSize: 11, color, width: 50 }}>
        {score.toFixed(4)}
      </span>
    </div>
  );
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  const val = payload[0].value;
  return (
    <div style={{
      background: "var(--surface)", border: "1px solid var(--border-hi)",
      borderRadius: 6, padding: "8px 12px", fontSize: 12,
    }}>
      <div style={{ color: "var(--muted)", marginBottom: 4 }}>{label}</div>
      <div style={{ color: val >= 0 ? "var(--accent)" : "var(--red)", fontFamily: "var(--mono)" }}>
        {val >= 0 ? "+" : ""}{val.toFixed(2)}%
      </div>
    </div>
  );
};

export default function Analytics() {
  const [window_, setWindow] = useState(7);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = async (w) => {
    setLoading(true);
    try {
      const r = await getAnalytics(w);
      setData(r);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(window_); }, [window_]);

  const assets = data?.assets ?? [];

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Analytics</h1>
        <p className="page-subtitle">Price &amp; volume change, momentum scores</p>
      </div>

      <div className="controls">
        <span className="label">Window:</span>
        {WINDOWS.map(w => (
          <button
            key={w}
            className={`btn btn-ghost ${window_ === w ? "active" : ""}`}
            onClick={() => setWindow(w)}
            style={{ padding: "6px 14px", fontSize: 12 }}
          >
            {w}d
          </button>
        ))}
      </div>

      {loading ? (
        <div className="loading">Computing analytics…</div>
      ) : (
        <>
          <div className="two-col">
            {/* Price Change Chart */}
            <div className="card">
              <div className="card-title">Price Change % ({window_}d)</div>
              <div className="chart-wrap">
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={assets} margin={{ top: 4, right: 4, bottom: 4, left: -10 }}>
                    <XAxis dataKey="symbol" tick={{ fill: "var(--muted)", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill: "var(--muted)", fontSize: 10 }} axisLine={false} tickLine={false} />
                    <Tooltip content={<CustomTooltip />} cursor={{ fill: "var(--border)" }} />
                    <ReferenceLine y={0} stroke="var(--border-hi)" />
                    <Bar dataKey="price_change_pct" radius={[3, 3, 0, 0]}>
                      {assets.map((a) => (
                        <Cell
                          key={a.symbol}
                          fill={a.price_change_pct >= 0 ? "var(--accent)" : "var(--red)"}
                          fillOpacity={0.85}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Volume Change Chart */}
            <div className="card">
              <div className="card-title">Volume Change % ({window_}d)</div>
              <div className="chart-wrap">
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={assets} margin={{ top: 4, right: 4, bottom: 4, left: -10 }}>
                    <XAxis dataKey="symbol" tick={{ fill: "var(--muted)", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill: "var(--muted)", fontSize: 10 }} axisLine={false} tickLine={false} />
                    <Tooltip content={<CustomTooltip />} cursor={{ fill: "var(--border)" }} />
                    <ReferenceLine y={0} stroke="var(--border-hi)" />
                    <Bar dataKey="volume_change_pct" radius={[3, 3, 0, 0]}>
                      {assets.map((a) => (
                        <Cell
                          key={a.symbol}
                          fill={a.volume_change_pct >= 0 ? "var(--blue)" : "var(--red)"}
                          fillOpacity={0.85}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Momentum table */}
          <div className="card">
            <div className="card-title">Momentum Scores (price / SMA{window_})</div>
            <table className="market-table">
              <thead>
                <tr>
                  <th>Asset</th>
                  <th className="right">Price</th>
                  <th className="right">Δ Price</th>
                  <th className="right">Δ Volume</th>
                  <th>Momentum</th>
                </tr>
              </thead>
              <tbody>
                {assets.map(a => (
                  <tr key={a.symbol}>
                    <td>
                      <div className="coin-cell">
                        <div>
                          <div className="coin-symbol">{a.symbol}</div>
                          <div className="coin-name">{a.name}</div>
                        </div>
                      </div>
                    </td>
                    <td className="right price-val">
                      {a.current_price >= 1
                        ? `$${a.current_price.toLocaleString("en-US", { maximumFractionDigits: 2 })}`
                        : `$${a.current_price.toFixed(4)}`}
                    </td>
                    <td className={`right ${a.price_change_pct >= 0 ? "change-pos" : "change-neg"}`}>
                      {a.price_change_pct >= 0 ? "+" : ""}{a.price_change_pct.toFixed(2)}%
                    </td>
                    <td className={`right ${a.volume_change_pct >= 0 ? "change-pos" : "change-neg"}`}>
                      {a.volume_change_pct >= 0 ? "+" : ""}{a.volume_change_pct.toFixed(2)}%
                    </td>
                    <td style={{ minWidth: 180 }}>
                      <MomentumBar score={a.momentum_score} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

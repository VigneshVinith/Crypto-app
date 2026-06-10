import { useState, useEffect } from "react";
import { runStrategy, getStrategyResults } from "../api";

export default function Strategy() {
  const [strategy, setStrategy] = useState("ma_crossover");
  const [windowShort, setWindowShort] = useState(5);
  const [windowLong, setWindowLong] = useState(20);
  const [momentum_threshold, setThreshold] = useState(0.02);
  const [running, setRunning] = useState(false);
  const [results, setResults] = useState([]);
  const [lastRun, setLastRun] = useState(null);
  const [error, setError] = useState(null);

  const loadResults = async () => {
    try {
      const r = await getStrategyResults();
      setResults(r.results || []);
    } catch (e) { /* no results yet */ }
  };

  useEffect(() => { loadResults(); }, []);

  const handleRun = async () => {
    setError(null);
    setRunning(true);
    try {
      const payload = {
        strategy,
        window_short: Number(windowShort),
        window_long: Number(windowLong),
        momentum_threshold: Number(momentum_threshold),
      };
      const r = await runStrategy(payload);
      setResults(r.results || []);
      setLastRun(new Date().toLocaleTimeString());
    } catch (e) {
      const msg = e.response?.data?.detail;
      setError(Array.isArray(msg) ? msg.map(d => d.msg).join(", ") : String(msg ?? e.message));
    } finally {
      setRunning(false);
    }
  };

  const counts = results.reduce(
    (acc, r) => { acc[r.signal] = (acc[r.signal] || 0) + 1; return acc; },
    { BUY: 0, SELL: 0, HOLD: 0 }
  );

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Strategy Runner</h1>
        <p className="page-subtitle">Apply rule-based strategies to historical price data</p>
      </div>

      {/* Config form */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-title">Configuration</div>
        <div className="strategy-form">
          <div className="form-field">
            <label className="label">Strategy</label>
            <select className="select" value={strategy} onChange={e => setStrategy(e.target.value)}>
              <option value="ma_crossover">MA Crossover</option>
              <option value="momentum">Momentum Threshold</option>
            </select>
          </div>

          {strategy === "ma_crossover" && (
            <>
              <div className="form-field">
                <label className="label">Short window</label>
                <input
                  className="input"
                  type="number" min={2} max={50}
                  value={windowShort}
                  onChange={e => setWindowShort(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label className="label">Long window</label>
                <input
                  className="input"
                  type="number" min={5} max={200}
                  value={windowLong}
                  onChange={e => setWindowLong(e.target.value)}
                />
              </div>
            </>
          )}

          {strategy === "momentum" && (
            <>
              <div className="form-field">
                <label className="label">Lookback periods</label>
                <input
                  className="input"
                  type="number" min={2} max={50}
                  value={windowShort}
                  onChange={e => setWindowShort(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label className="label">Threshold (0–1)</label>
                <input
                  className="input"
                  type="number" min={0} max={1} step={0.01}
                  value={momentum_threshold}
                  onChange={e => setThreshold(e.target.value)}
                />
              </div>
            </>
          )}

          <div className="form-field" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-primary" onClick={handleRun} disabled={running}>
              {running ? "Running…" : "▶ Run Strategy"}
            </button>
          </div>
        </div>

        {error && (
          <div style={{ color: "var(--red)", fontSize: 13, marginTop: 8, fontFamily: "var(--mono)" }}>
            ✕ {error}
          </div>
        )}

        {strategy === "ma_crossover" && (
          <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 8 }}>
            <strong style={{ color: "var(--text)" }}>Logic:</strong> BUY when MA{windowShort} crosses above MA{windowLong} · 
            SELL when it crosses below · HOLD otherwise
          </div>
        )}
        {strategy === "momentum" && (
          <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 8 }}>
            <strong style={{ color: "var(--text)" }}>Logic:</strong> BUY when price rose &gt;{(momentum_threshold*100).toFixed(1)}% over {windowShort} periods · 
            SELL if fell below −{(momentum_threshold*100).toFixed(1)}% · HOLD otherwise
          </div>
        )}
      </div>

      {/* Signal summary */}
      {results.length > 0 && (
        <>
          <div className="stat-grid" style={{ gridTemplateColumns: "repeat(3, 1fr)", marginBottom: 20 }}>
            <div className="stat-card" style={{ borderColor: "var(--accent)" }}>
              <div className="stat-label">BUY signals</div>
              <div className="stat-value" style={{ color: "var(--accent)" }}>{counts.BUY}</div>
              {lastRun && <div className="stat-sub">as of {lastRun}</div>}
            </div>
            <div className="stat-card" style={{ borderColor: "var(--red)" }}>
              <div className="stat-label">SELL signals</div>
              <div className="stat-value" style={{ color: "var(--red)" }}>{counts.SELL}</div>
            </div>
            <div className="stat-card" style={{ borderColor: "var(--yellow)" }}>
              <div className="stat-label">HOLD signals</div>
              <div className="stat-value" style={{ color: "var(--yellow)" }}>{counts.HOLD}</div>
            </div>
          </div>

          <div className="card">
            <div className="card-title">Signals</div>
            <table className="market-table">
              <thead>
                <tr>
                  <th>Asset</th>
                  <th>Signal</th>
                  <th>MA Short</th>
                  <th>MA Long</th>
                  <th>Reasoning</th>
                  <th className="right">Time</th>
                </tr>
              </thead>
              <tbody>
                {results.map((r, i) => (
                  <tr key={i}>
                    <td>
                      <div className="coin-symbol">{r.symbol}</div>
                      <div className="coin-name">{r.name}</div>
                    </td>
                    <td><span className={`badge badge-${r.signal}`}>{r.signal}</span></td>
                    <td style={{ fontFamily: "var(--mono)", fontSize: 12 }}>
                      {r.short_ma != null ? r.short_ma.toFixed(4) : "—"}
                    </td>
                    <td style={{ fontFamily: "var(--mono)", fontSize: 12 }}>
                      {r.long_ma != null ? r.long_ma.toFixed(4) : "—"}
                    </td>
                    <td className="reasoning">{r.reasoning}</td>
                    <td className="right" style={{ color: "var(--muted)", fontSize: 11 }}>
                      {new Date(r.created_at).toLocaleTimeString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {results.length === 0 && !running && (
        <div className="empty">No signals yet — run a strategy above to generate signals.</div>
      )}
    </div>
  );
}

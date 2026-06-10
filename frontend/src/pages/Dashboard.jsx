import { useState, useEffect } from "react";
import { getMarkets } from "../api";

function fmt(n, decimals = 2) {
  if (n >= 1_000_000_000) return `$${(n / 1e9).toFixed(2)}B`;
  if (n >= 1_000_000)     return `$${(n / 1e6).toFixed(2)}M`;
  if (n >= 1_000)         return `$${(n / 1e3).toFixed(2)}K`;
  return `$${n.toFixed(decimals)}`;
}

function fmtPrice(p) {
  if (p >= 1000) return `$${p.toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
  if (p >= 1)    return `$${p.toFixed(4)}`;
  return `$${p.toFixed(6)}`;
}

export default function Dashboard() {
  const [markets, setMarkets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [lastRefresh, setLastRefresh] = useState(null);

  const load = async () => {
    try {
      const data = await getMarkets();
      setMarkets(data);
      setLastRefresh(new Date().toLocaleTimeString());
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const totalMarketCap = markets.reduce((s, m) => s + m.market_cap, 0);
  const totalVolume    = markets.reduce((s, m) => s + m.volume_24h, 0);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Market Overview</h1>
        <p className="page-subtitle">
          Top {markets.length} assets by market cap
          {lastRefresh && ` · Updated ${lastRefresh}`}
        </p>
      </div>

      <div className="stat-grid">
        <div className="stat-card">
          <div className="stat-label">Total Market Cap</div>
          <div className="stat-value">{fmt(totalMarketCap)}</div>
          <div className="stat-sub">top {markets.length} assets</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">24h Volume</div>
          <div className="stat-value">{fmt(totalVolume)}</div>
          <div className="stat-sub">combined</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">BTC Price</div>
          <div className="stat-value" style={{ fontSize: 18 }}>
            {markets.find(m => m.symbol === "BTC") ? fmtPrice(markets.find(m => m.symbol === "BTC").price_usd) : "—"}
          </div>
          <div className="stat-sub">Bitcoin</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">ETH Price</div>
          <div className="stat-value" style={{ fontSize: 18 }}>
            {markets.find(m => m.symbol === "ETH") ? fmtPrice(markets.find(m => m.symbol === "ETH").price_usd) : "—"}
          </div>
          <div className="stat-sub">Ethereum</div>
        </div>
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 0 }}>Live Prices</div>
          <button className="btn btn-ghost" onClick={load} style={{ fontSize: 12, padding: "5px 12px" }}>
            ↻ Refresh
          </button>
        </div>

        {loading ? (
          <div className="loading">Loading market data…</div>
        ) : (
          <table className="market-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Asset</th>
                <th className="right">Price</th>
                <th className="right">Market Cap</th>
                <th className="right">24h Volume</th>
                <th className="right">Last Update</th>
              </tr>
            </thead>
            <tbody>
              {markets.map((m) => (
                <tr key={m.symbol}>
                  <td style={{ color: "var(--muted)", fontFamily: "var(--mono)", fontSize: 11 }}>{m.rank}</td>
                  <td>
                    <div className="coin-cell">
                      <div>
                        <div className="coin-symbol">{m.symbol}</div>
                        <div className="coin-name">{m.name}</div>
                      </div>
                    </div>
                  </td>
                  <td className="right price-val">{fmtPrice(m.price_usd)}</td>
                  <td className="right">{fmt(m.market_cap)}</td>
                  <td className="right">{fmt(m.volume_24h)}</td>
                  <td className="right" style={{ color: "var(--muted)", fontSize: 11 }}>
                    {new Date(m.timestamp).toLocaleTimeString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

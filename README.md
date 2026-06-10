# CryptoLens — Crypto Market Analytics

A full-stack application for ingesting, storing, and analysing cryptocurrency market data, with a rule-based strategy/signal engine.

---

## 1. Setup Instructions

### Prerequisites

| Tool | Minimum Version | Check |
|---|---|---|
| Python | 3.11+ | `python --version` |
| pip | any | `pip --version` |
| Node.js | 18+ | `node --version` |
| npm | 8+ | `npm --version` |

### Step 1 — Backend

```bash
cd crypto-app/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

On startup you should see:

```
INFO  Initialising database…
INFO  Running initial data ingestion…
INFO  Initial ingestion complete — 10 coins stored
INFO  Scheduler started — refreshing every 5 min
INFO  Uvicorn running on http://0.0.0.0:8000
```

Interactive API docs: **http://localhost:8000/docs**

### Step 2 — Frontend (separate terminal)

```bash
cd crypto-app/frontend
npm install
npm run dev
```

Open the app at **http://localhost:5173**

### Common Issues

**Port conflict** — change the backend port and update `frontend-new/src/api.js` `baseURL` to match:
```bash
uvicorn main:app --reload --port 8001
```

**`ModuleNotFoundError`** — uvicorn must be run from inside `backend/`, not the project root. All imports are relative to that directory.

**CORS error** — the backend allows `localhost:5173` and `localhost:3000` by default. Add other origins to `cors_origins` in `backend/config.py`.

---

## 2. Data Source

**CoinGecko Public API** — https://www.coingecko.com/en/api

- Free tier, no API key required
- Endpoint used: `GET /api/v3/coins/markets?vs_currency=usd&order=market_cap_desc`
- Returns price, 24h volume, market cap, and rank for the top N coins

If CoinGecko is rate-limited or unavailable, the application automatically falls back to a built-in mock dataset of 10 realistic coins with small random price variations per ingestion cycle. All features — analytics, strategy signals, history charts — work fully offline without any configuration change.

---

## 3. Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    FastAPI Backend                       │
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐ │
│  │   Routers   │  │   Services   │  │ APScheduler    │ │
│  │ /markets    │  │  ingestion   │  │ refresh every  │ │
│  │ /analytics  │  │  analytics   │  │ 5 minutes      │ │
│  │ /strategy   │  │  strategy    │  └────────────────┘ │
│  └─────────────┘  └──────────────┘                     │
│                                                         │
│  ┌──────────────────┐   ┌──────────────────────────┐   │
│  │  Pydantic v2     │   │  SQLAlchemy (async)       │   │
│  │  schemas + DTOs  │   │  SQLite via aiosqlite     │   │
│  └──────────────────┘   └──────────────────────────┘   │
└───────────────────────────┬─────────────────────────────┘
                            │ JSON / REST
              ┌─────────────▼─────────────┐
              │     React Frontend         │
              │  Vite · Recharts · CSS     │
              │  Dashboard / History /     │
              │  Analytics / Strategy      │
              └─────────────┬─────────────┘
                            │ HTTP
              ┌─────────────▼─────────────┐
              │     CoinGecko API          │
              │   (or mock fallback)       │
              └───────────────────────────┘
```

### Folder Structure

```
crypto-app/
├── backend/
│   ├── main.py                  # FastAPI app + lifespan startup
│   ├── config.py                # Pydantic BaseSettings
│   ├── database.py              # Async SQLAlchemy engine + session factory
│   ├── models.py                # ORM: Asset, PriceSnapshot, StrategySignal
│   ├── schemas.py               # All Pydantic v2 request/response schemas + DTOs
│   ├── scheduler.py             # APScheduler — periodic data refresh
│   ├── routers/
│   │   ├── markets.py           # GET /markets, /prices, /history
│   │   ├── analytics.py         # GET /analytics
│   │   └── strategy.py          # POST /strategy/run, GET /strategy/results
│   └── services/
│       ├── ingestion.py         # CoinGecko fetch → DB upsert pipeline
│       ├── analytics.py         # Pandas + NumPy computations
│       └── strategy/
│           ├── base.py          # Abstract BaseStrategy interface
│           ├── ma_crossover.py  # Moving Average Crossover implementation
│           ├── momentum.py      # Momentum Threshold implementation
│           └── runner.py        # Strategy factory + signal persistence
└── frontend-new/
    └── src/
        ├── api.js               # Axios API client
        ├── pages/
        │   ├── Dashboard.jsx    # Live market table + stat cards
        │   ├── History.jsx      # Price line chart per asset
        │   ├── Analytics.jsx    # Bar charts + momentum table
        │   └── Strategy.jsx     # Strategy config form + signal table
        └── index.css            # Dark terminal-inspired theme
```

### Database Schema

**`assets`** — one row per tracked coin, upserted on each ingestion.

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| coingecko_id | str | e.g. `bitcoin` |
| symbol | str | e.g. `BTC` |
| name | str | e.g. `Bitcoin` |
| rank | int | market cap rank |
| last_updated | datetime | |

**`price_snapshots`** — one row per ingestion cycle per coin (append-only).

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| asset_id | FK → assets | |
| price_usd | float | |
| volume_24h | float | |
| market_cap | float | |
| timestamp | datetime | indexed |

**`strategy_signals`** — latest signal per coin per strategy, replaced on each run.

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| asset_id | FK → assets | |
| signal | str | `BUY` / `SELL` / `HOLD` |
| strategy_name | str | |
| reasoning | str | human-readable explanation |
| short_ma | float? | MA Crossover only |
| long_ma | float? | MA Crossover only |
| created_at | datetime | |

### Pydantic Usage

- `BaseSettings` in `config.py` for all configuration — no `os.getenv()` scattered around
- `CoinGeckoMarketItem` is a dedicated DTO for the external API — unknown fields silently ignored
- Separate Request vs Response models — never one model serving both purposes
- `ConfigDict(from_attributes=True)` on all ORM-mapped response schemas
- `Field(ge=..., le=...)` on all numeric inputs
- `@model_validator(mode="after")` enforces `window_short < window_long` at the schema level

---

## 4. Strategy Explanation

Strategies live in `backend/services/strategy/`. Each implements the `BaseStrategy` abstract base class:

```python
class BaseStrategy(ABC):
    @abstractmethod
    def run(self, df: pd.DataFrame) -> StrategyResult:
        ...
```

The `runner.py` factory selects the correct strategy from the validated request, runs it against each asset's full price history, and persists the result. Previous signals for that strategy are deleted before writing new ones, so the results table always reflects the latest run.

### Moving Average Crossover (`ma_crossover`)

Uses two simple moving averages of different lengths computed over stored price snapshots.

| Condition | Signal |
|---|---|
| Short MA crosses **above** long MA | **BUY** |
| Short MA crosses **below** long MA | **SELL** |
| No crossover detected | **HOLD** |

A crossover is detected only on the transition — previous and current MA values are both checked to identify the crossing event. This prevents repeatedly signalling while the short MA simply remains above the long MA.

Default parameters: short window = 5, long window = 20. Both are configurable via the UI.

### Momentum Threshold (`momentum`)

Measures percentage price change over a lookback window and compares it against a threshold.

| Condition | Signal |
|---|---|
| Price rose more than `+threshold` over N periods | **BUY** |
| Price fell more than `-threshold` over N periods | **SELL** |
| Price change within `±threshold` | **HOLD** |

Default parameters: lookback = 5 periods, threshold = 2%. Both are configurable via the UI.

Note: the MA Short / MA Long columns in the signal table are only populated by the MA Crossover strategy. They show `—` for Momentum runs because that strategy does not compute moving averages.

### Adding a New Strategy

1. Create `backend/services/strategy/my_strategy.py` extending `BaseStrategy`
2. Register it in the `_build_strategy` factory in `runner.py`
3. Add it to the `Literal` type in `StrategyRunRequest` in `schemas.py`
4. Add it to the dropdown in `frontend-new/src/pages/Strategy.jsx`

No other files need to change.

---

## 5. Assumptions and Limitations

**Data freshness** — the scheduler refreshes every 5 minutes, so prices between cycles are stale. The frontend does not auto-refresh; a manual reload is required to see updated prices.

**SQLite for storage** — suitable for development and demonstration but not for concurrent writes at production scale. A single writer lock means the scheduler and API cannot write simultaneously under load.

**Strategy windows are in snapshot counts, not time** — with a 5-minute refresh interval, a short window of 5 represents 25 minutes of history, not 5 days. This differs from conventional trading indicators, which count days or candles.

**Mock data has no autocorrelation** — the fallback mock data applies independent random noise per cycle. Real price series exhibit momentum and mean-reversion. Strategies will produce signals on mock data, but those signals have no predictive meaning.

**No authentication** — all API endpoints are publicly accessible. Not suitable for any deployment without adding an auth layer.

**Not financial advice** — signals are generated by simple rule-based algorithms on limited data and should not be used to inform real trading decisions.

---

## 6. Possible Improvements

**Production database** — migrate to PostgreSQL with `asyncpg` and add Alembic for schema migrations, eliminating the SQLite write-lock bottleneck.

**Backtesting module** — replay stored snapshots through a strategy and compute basic performance metrics (win rate, Sharpe ratio, max drawdown) to make strategy comparison meaningful.

**Additional strategies** — RSI, Bollinger Bands, and VWAP crossover are natural extensions. The abstract base class keeps each addition isolated and independently testable.

**Frontend auto-refresh** — poll `/markets` every 30 seconds on the Dashboard so prices update without a manual click.

**Signal alerts** — send a notification (email or in-app toast) when a BUY or SELL signal is generated for a watched asset.

**Configurable coin count** — expose the number of tracked assets as a UI setting rather than a fixed config value.

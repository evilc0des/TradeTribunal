# Architecture

TradeTribunal is a trust-gated autonomous trading agent. It does not assume access to capital — it earns it through verifiable, auditable behavior. Every trade passes through a multi-agent tribunal, gets signed with EIP-712, validated against 4 checkpoint types, and feeds back into a reputation system that controls future capital access.

---

## System Overview

```
┌───────────────────────────────────────────────────────────────────────────┐
│                          TradeCycle Orchestrator                          │
│                                                                           │
│  ┌──────────┐   ┌──────────┐   ┌──────────────────────────────┐          │
│  │ Research  │──▶│Technical │──▶│         Tribunal Engine       │          │
│  │  Agent    │   │  Agent   │   │                              │          │
│  └──────────┘   └──────────┘   │  Prosecutor ──▶ Defense       │          │
│                                 │       │            │          │          │
│                                 │       ▼            ▼          │          │
│                                 │  Risk Officer ──▶ Veto Rules  │          │
│                                 │       │            │          │          │
│                                 │       ▼            ▼          │          │
│                                 │         Judge (verdict)       │          │
│                                 └──────────┬───────────────────┘          │
│                                             │                              │
│                          ┌──────────────────┼──────────────────┐          │
│                          │  if APPROVE       │  if REJECT/DEFER│          │
│                          ▼                   ▼                  │          │
│                   ┌─────────────┐     skip execution            │          │
│                   │  Market Data│                                │          │
│                   │  Adapter    │                                │          │
│                   └──────┬──────┘                                │          │
│                          ▼                                       │          │
│                   ┌─────────────┐                                │          │
│                   │  EIP-712    │                                │          │
│                   │  Sign Intent│                                │          │
│                   └──────┬──────┘                                │          │
│                          ▼                                       │          │
│                   ┌─────────────┐                                │          │
│                   │  Execution  │                                │          │
│                   │  Adapter    │                                │          │
│                   └──────┬──────┘                                │          │
│                          ▼                                       │          │
│                   ┌─────────────┐                                │          │
│                   │  Outcome    │                                │          │
│                   │  Record     │                                │          │
│                   └──────┬──────┘                                │          │
│                          ▼                                       │          │
│  ┌──────────────┐  ┌─────┴──────┐  ┌────────────┐               │          │
│  │  Watchdog    │  │ Validation │  │ Reputation  │               │          │
│  │  Service     │  │  Engine    │──▶│  Scoring   │               │          │
│  └──────┬───────┘  └────────────┘  └──────┬─────┘               │          │
│         │                                  ▼                     │          │
│         │                          ┌────────────┐                │          │
│         └─────────────────────────▶│  Treasury  │                │          │
│              incidents              │  Manager   │                │          │
│                                    └────────────┘                │          │
│                                                                    │        │
│  ┌──────────────┐                                                  │        │
│  │   Identity   │  ERC-8004 agent identity (local registry)        │        │
│  │   Registry   │  auto-registered on startup                      │        │
│  └──────────────┘                                                  │        │
│                                                                    │        │
│  ┌───────────────────────────────────────────────────────────────┐ │        │
│  │                    SQLite Storage Layer                        │ │        │
│  │  dossiers │ technicals │ verdicts │ intents │ receipts │ ...  │ │        │
│  │  validations │ agent_identities │ incidents │ cycles          │ │        │
│  └───────────────────────────────────────────────────────────────┘ │        │
└───────────────────────────────────────────────────────────────────────────┘
         │                                              │
    FastAPI /api                                  React Dashboard
    (port 3000)                               (port 5173, 4 pages)
```

---

## Project Structure

```
TradeTribunal/
├── main.py                     # FastAPI app entry point
├── config.py                   # Settings (pydantic-settings, .env)
├── logging_config.py           # structlog JSON logging
├── pyproject.toml              # Python deps (uv)
│
├── agents/                     # Decision-making agents
│   ├── base.py                 # AgentProtocol + AgentOutput
│   ├── research.py             # ResearchAgent — market dossier
│   ├── research_scenarios.py   # 4 canned scenarios for mock mode
│   ├── technical.py            # TechnicalSignalAgent — timing confirmation
│   ├── prosecutor.py           # ProsecutorAgent — builds trade case
│   ├── defense.py              # DefenseAgent — challenges trade case
│   ├── risk_officer.py         # RiskOfficerAgent — sizing + vetoes
│   └── judge.py                # JudgeAgent — final verdict
│
├── schemas/                    # Pydantic v2 data models
│   ├── enums.py                # All enumerations
│   ├── research.py             # ResearchDossier, MacroEvent
│   ├── technical.py            # TechnicalConfirmation
│   ├── tribunal.py             # ProsecutorCase, DefenseCase, JudgeVerdict, ...
│   ├── trade.py                # TradeIntent, ExecutionReceipt
│   ├── outcome.py              # OutcomeRecord
│   ├── market.py               # TickerData, Candle, OrderStatus, Position
│   ├── trust.py                # ReputationSnapshot, ValidationCheckpoint
│   └── treasury.py             # TreasuryTierSnapshot, IncidentRecord
│
├── execution/                  # Orchestration and execution
│   ├── orchestrator.py         # TradeCycle — full lifecycle coordinator
│   ├── tribunal.py             # TribunalEngine — debate orchestration
│   ├── veto_rules.py           # 7 hard-stop rules
│   ├── mock_executor.py        # MockMarketDataAdapter + MockExecutionAdapter
│   └── watchdog.py             # WatchdogService — health monitoring + incidents
│
├── trust/                      # Trust, signing, and capital control
│   ├── treasury.py             # TreasuryManager — tier promotion/demotion
│   ├── reputation.py           # Reputation scoring formula
│   ├── signing.py              # EIP-712 typed data signing
│   ├── wallet.py               # Agent wallet management
│   ├── validation.py           # ValidationEngine — 4-checkpoint pipeline
│   ├── identity.py             # AgentIdentity dataclass + IdentityRegistry protocol
│   ├── local_registry.py       # SQLite-backed identity registry
│   └── chain_registry.py       # ERC-8004 chain registry stub
│
├── storage/                    # Persistence
│   ├── database.py             # SQLAlchemy async engine + session
│   ├── models.py               # 12 ORM table models
│   └── repository.py           # CRUD functions
│
├── connectors/                 # External service adapters
│   ├── __init__.py             # Adapter factory (create_adapters)
│   ├── llm.py                  # litellm wrapper (multi-provider + mock)
│   ├── exchange.py             # MarketDataAdapter + ExecutionAdapter protocols
│   └── kraken.py               # Kraken REST API adapter (market data + execution)
│
├── api/                        # HTTP API
│   └── routes.py               # FastAPI router (16 endpoints)
│
├── dashboard/                  # React frontend
│   └── src/
│       ├── api/client.ts       # Typed API client (16 endpoint functions)
│       └── pages/
│           ├── Overview.tsx     # Run cycles, view history
│           ├── Treasury.tsx     # Tier ladder, promotion/demotion, incidents
│           ├── TradeDetail.tsx  # Full cycle view with tribunal transcript
│           └── Analytics.tsx    # Performance stats, PnL chart, scenarios
│
├── scripts/
│   └── run_cycle.py            # CLI entry point
│
├── tests/                      # pytest suite (98 tests)
│   ├── conftest.py
│   ├── test_schemas.py         # 20 tests — Pydantic model validation
│   ├── test_tribunal.py        # 7 tests — tribunal engine logic
│   ├── test_treasury.py        # 13 tests — tier promotion/demotion
│   ├── test_signing.py         # 5 tests — EIP-712 signing
│   ├── test_veto_rules.py      # 12 tests — hard-stop rules
│   ├── test_orchestrator.py    # 5 tests — full cycle integration
│   ├── test_exchange_adapter.py # 10 tests — mock adapters
│   ├── test_watchdog.py        # 11 tests — watchdog service
│   ├── test_validation.py      # 14 tests — validation engine
│   └── test_identity.py        # 10 tests — identity registry
│
└── docs/
    ├── api.md                  # API reference
    └── architecture.md         # This file
```

---

## Trade Lifecycle

A single cycle executes these steps in order:

### 1. Research

The **Research Agent** produces a `ResearchDossier` containing:
- Macro event calendar and impact ratings
- News risk score (0–1)
- Fed/central bank stance
- Open interest and positioning context
- Seasonality bias
- Market regime classification (risk-on, risk-off, neutral, high/low vol)
- Directional thesis and confidence score
- Blackout status (upcoming high-impact events)
- Data freshness flags

In mock mode, one of four canned scenarios is selected: `bullish`, `bearish`, `blackout`, or `conflicting`.

### 2. Technical Confirmation

The **Technical Signal Agent** produces a `TechnicalConfirmation`:
- Higher-timeframe trend direction (up/down/sideways)
- ATR volatility regime (low/normal/high/extreme)
- Timing trigger signal description
- Binary thesis confirmation (yes/no)
- Invalidation price level (used as stop loss)

Technical analysis does not lead the trade. It only confirms or denies timing.

### 3. Tribunal Debate

The **Tribunal Engine** orchestrates a structured four-agent debate:

**Prosecutor** builds the trade case:
- Formulates thesis, catalyst, and invalidation
- Adjusts confidence: +0.10 if technical confirms, −0.15 if it doesn't
- Gathers supporting evidence bullets

**Defense** challenges the case by looking for:
- Event risk (hard objection if news risk ≥ 0.80)
- Stale data fields (soft objection)
- Weak prosecutor confidence < 0.50 (soft objection)
- No technical confirmation (soft objection)
- Recommends: `proceed`, `delay`, or `reject`

**Risk Officer** evaluates capital compliance:
- Position size from treasury tier limits
- Maximum loss per trade and daily loss cap
- Tier-0 veto (observe-only mode)

**Veto Rules** — seven hard-stop checks that override all other logic:

| Rule | Trigger | Effect |
|------|---------|--------|
| Macro Blackout | `blackout_active == true` | Immediate reject |
| Extreme News Risk | `news_risk_score ≥ 0.80` | Immediate reject |
| Missing Thesis | Empty `directional_thesis` | Immediate reject |
| Tier Zero | `current_tier == tier_0` | Immediate reject |
| Confidence Floor | `confidence < 0.20` | Immediate reject |
| Watchdog Unhealthy | `watchdog.healthy == false` | Immediate reject |
| Daily Drawdown | Daily PnL < negative drawdown cap | Immediate reject |

**Judge** delivers the final verdict:
1. Any hard veto → **REJECT**
2. Risk officer vetoes → **REJECT**
3. Defense hard objections → **REJECT**
4. Prosecutor confidence ≥ 0.55 and tier-compliant → **APPROVE**
5. Prosecutor confidence ≥ 0.40 → **DEFER**
6. Below 0.40 → **REJECT**

The output is a `TribunalTranscript` containing every agent's case and the binding verdict.

### 4. Signing (if approved)

When the judge approves:
- A `TradeIntent` is created with entry price, stop, take-profit, and position size
- The intent is signed using **EIP-712 typed data** with domain `TradeTribunal v1`
- The signature, intent hash, and signer address are attached to the intent
- Signature can be independently verified against the agent's wallet address

### 5. Execution (if approved)

The signed intent is submitted to the execution adapter:
- In **mock mode**, `MockExecutionAdapter` simulates fills with random slippage (−5 to +15 bps) and 0.1% fees
- In **paper mode**, `KrakenExecutionAdapter` sends validate-only requests to Kraken REST API
- In **live mode**, `KrakenExecutionAdapter` submits real orders with HMAC-SHA512 signed requests
- The adapter is selected via `config.exchange_mode` (`mock`, `paper`, `live`)
- Market data (ticker/OHLC) is fetched through the corresponding `MarketDataAdapter`
- Returns an `ExecutionReceipt` with fill price, size, fees, and status

### 6. Outcome Recording

A mock outcome is generated:
- 60% win rate (random)
- Winners: 1–2.5× risk-reward at take-profit
- Losers: exit at stop loss
- Records P&L (absolute and percentage), hold duration, and exit reason

### 7. Reputation Update

The **reputation scoring formula** runs across all historical outcomes:

$$\text{score} = 0.30 \cdot S_{pnl} + 0.20 \cdot S_{validation} + 0.15 \cdot S_{consistency} - 0.20 \cdot P_{drawdown} - 0.15 \cdot P_{incidents}$$

| Component | Calculation | Weight |
|-----------|-------------|--------|
| PnL Score | `clamp((avg_pnl_pct + 5) × 10, 0, 100)` | +30% |
| Validation Score | `validation_input × 100` | +20% |
| Consistency Bonus | `win_rate × 100` | +15% |
| Drawdown Penalty | `min(max_drawdown × 500, 100)` | −20% |
| Incident Penalty | `min(sum_of_penalties, 100)` | −15% |

Total score ranges from 0 to 100 and drives treasury tier changes.

### 8. Watchdog Health Check

The **Watchdog Service** runs as a background async loop and monitors system health:
- **Heartbeat**: Tracks last heartbeat timestamp; reports incident if stale > timeout (default 30s)
- **Drawdown**: Checks if daily PnL breaches the tier's daily loss cap
- **Execution Mismatch**: Detects if fill price deviates > 5% from intended entry
- **Blackout Violation**: Flags trades executed during active macro blackout windows

Incidents detected by the watchdog are persisted, apply reputation penalties, and feed into veto rules (unhealthy watchdog vetoes new trades).

### 9. Validation

The **Validation Engine** runs 4 checkpoint types after each cycle:

| Checkpoint | What it checks |
|------------|----------------|
| `research_completeness` | Directional thesis present, confidence > 0, non-empty dossier |
| `risk_compliance` | Tier compliance, daily risk OK, no vetoes in risk assessment |
| `execution_integrity` | Slippage ≤ 2%, fill size matches intent |
| `outcome_integrity` | Entry price matches fill, PnL sign matches direction |

Each checkpoint produces an evidence hash (SHA-256) and pass/fail status. The overall validation score (0–1) feeds directly into the reputation formula's `validation_score` component.

### 10. Treasury Tier Update

The **Treasury Manager** evaluates whether to promote, demote, or hold:

**Promotion criteria** (all must pass):

| Criterion | Threshold |
|-----------|-----------|
| Trades completed | ≥ 5 |
| Reputation score | ≥ 60 |
| Win rate | ≥ 55% |
| Max drawdown | ≤ 10% |

**Demotion triggers** (any one is sufficient):

| Trigger | Threshold |
|---------|-----------|
| Reputation score | < 30 |
| Max drawdown | > 10% |
| Critical incidents | ≥ 1 |
| High/critical incidents | ≥ 3 |

### 11. Persistence

Everything is written to SQLite via SQLAlchemy async:
- Research dossier, technical confirmation, tribunal transcript
- Trade intent, execution receipt, outcome
- Reputation snapshot, treasury tier snapshot
- Validation records (request + response + scores)
- Agent identity records (ERC-8004 local registry)
- Incident records with resolution status
- Cycle metadata linking all artifacts together

---

## Treasury Tiers

Capital access is controlled through four tiers:

| Tier | Max Position (BTC) | Daily Loss Cap | Per-Trade Max Loss | Description |
|------|--------------------|----------------|-------------------|-------------|
| **Tier 0** | 0.000 | $0 | $0 | Observe only. No trading. |
| **Tier 1** | 0.001 | $50 | $25 | Tiny trades. First paper trades. |
| **Tier 2** | 0.005 | $150 | $75 | Small trades. Validated behavior. |
| **Tier 3** | 0.010 | $300 | $150 | Moderate trades. Strong consistency. |

New agents start at Tier 0 and must earn promotion. Incidents apply point penalties:

| Severity | Penalty |
|----------|---------|
| Low | −2 pts |
| Medium | −5 pts |
| High | −15 pts |
| Critical | −30 pts |

---

## EIP-712 Signing

Every approved trade intent is signed using Ethereum's EIP-712 typed data standard.

**Domain:**
```
name:    "TradeTribunal"
version: "1"
chainId: 1 (configurable)
```

**TradeIntent message type:**
```
tribunal_id:  string
asset:        string
direction:    string
entry_price:  uint256  (price × 100, fixed-point)
stop_price:   uint256  (price × 100, fixed-point)
size:         uint256  (size × 1,000,000, fixed-point)
timestamp:    string   (ISO 8601)
```

Signing produces:
- `intent_hash` — keccak256 of the structured message
- `signature` — ECDSA signature (hex)
- `signer_address` — recovered Ethereum address

Verification:
- Reconstruct the typed data from the intent fields
- Recover the address from the signature
- Compare against the expected agent wallet address

---

## LLM Abstraction

The `connectors/llm.py` module wraps [litellm](https://github.com/BerriAI/litellm) for multi-provider support:

| Provider | Prefix | Example Model |
|----------|--------|---------------|
| OpenAI | (none) | `gpt-4o` |
| Anthropic | `anthropic/` | `anthropic/claude-sonnet-4-20250514` |
| Ollama | `ollama/` | `ollama/llama3` |

When `MOCK_LLM=true` (default), all LLM calls return a canned response without hitting any API. This enables full end-to-end testing without API keys.

---

## Storage Schema

Twelve SQLAlchemy ORM models mapped to SQLite tables:

| Table | Key Columns |
|-------|-------------|
| `research_dossiers` | asset, direction, confidence, news_risk_score, blackout_active, raw_json |
| `technical_confirmations` | asset, trend_direction, confirms_thesis, invalidation_price, raw_json |
| `tribunal_verdicts` | final_verdict, vetoed, veto_reason, judge_confidence, raw_json |
| `trade_intents` | tribunal_id, direction, entry_price, stop_price, size, intent_hash, signature |
| `execution_receipts` | trade_intent_id, fill_price, fill_size, status, fees |
| `outcomes` | trade_intent_id, entry_price, exit_price, pnl, pnl_pct, exit_reason |
| `reputation_snapshots` | total_score, pnl_score, drawdown_penalty, trades_count, win_rate |
| `treasury_tiers` | current_tier, max_position_size, daily_loss_cap, per_trade_max_loss |
| `incidents` | incident_type, severity, description, penalty_applied, resolved |
| `cycles` | scenario, final_verdict, links to all artifact IDs, raw_json |
| `validations` | cycle_id, overall_score, checkpoints_passed, checkpoints_total, request_json, response_json |
| `agent_identities` | agent_id, name, description, wallet_address, capabilities, status, metadata_uri |

Every table stores a `raw_json` column with the full Pydantic model serialization for lossless reconstruction.

---

## Configuration

All settings are loaded from environment variables (or `.env` file) via `pydantic-settings`:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `openai` | `openai`, `anthropic`, or `ollama` |
| `LLM_MODEL` | `gpt-4o` | Model name for the provider |
| `MOCK_LLM` | `true` | Use canned responses (no API calls) |
| `EXCHANGE_MODE` | `mock` | `mock`, `paper`, or `live` |
| `OPENAI_API_KEY` | — | Required if using OpenAI |
| `ANTHROPIC_API_KEY` | — | Required if using Anthropic |
| `KRAKEN_API_KEY` | — | Required for paper/live Kraken trading |
| `KRAKEN_API_SECRET` | — | Required for paper/live Kraken trading |
| `DATABASE_URL` | `sqlite+aiosqlite:///./trade_tribunal.db` | Database connection |
| `CHAIN_ID` | `1` | Ethereum chain ID for EIP-712 |
| `WALLET_PRIVATE_KEY` | — | Agent wallet key (auto-generates if empty) |
| `LOG_LEVEL` | `INFO` | Logging level |
| `LOG_FORMAT` | `json` | `json` for structured, `console` for human-readable |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.13+ |
| Package manager | uv |
| API framework | FastAPI + uvicorn |
| Data models | Pydantic v2 |
| Database | SQLAlchemy 2.0 async + aiosqlite (SQLite) |
| LLM abstraction | litellm |
| Signing | eth-account (EIP-712) |
| Logging | structlog (JSON) |
| Frontend | React 19 + Vite + TypeScript + Tailwind CSS v4 |
| Data fetching | @tanstack/react-query |
| Testing | pytest + pytest-asyncio (98 tests) |

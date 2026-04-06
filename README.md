# Trade Tribunal

A fundamental-first autonomous trading agent that must **earn** access to capital through verifiable behavior.

Trade Tribunal is a hackathon MVP that combines:
- autonomous trading execution through Kraken CLI
- trust, identity, validation, and reputation through ERC-8004
- a multi-agent tribunal that debates whether a trade should be allowed
- a treasury ladder that increases or decreases capital access based on performance, drawdown, incidents, and validation quality

---

## Quickstart

**Prerequisites:** Python 3.13+, [uv](https://docs.astral.sh/uv/), Node.js 18+

```bash
# Clone and install
cd TradeTribunal
uv sync --all-extras

# Run the API server (mock mode, no API keys needed)
uv run uvicorn main:app --port 3000

# Run a trade cycle from the CLI
uv run python scripts/run_cycle.py --scenario bullish

# Run all 4 scenarios
uv run python scripts/run_cycle.py --scenario bearish
uv run python scripts/run_cycle.py --scenario blackout
uv run python scripts/run_cycle.py --scenario conflicting

# Run tests (98 tests)
uv run pytest tests/ -v

# Start the dashboard (separate terminal)
cd dashboard
npm install
npm run dev
```

API is at `http://localhost:3000/api`, dashboard at `http://localhost:5173`.

See `.env.template` for all configuration options.

---

## Documentation

- **[API Reference](docs/api.md)** — all endpoints, request/response shapes, scenario behavior
- **[Architecture](docs/architecture.md)** — system design, trade lifecycle, tribunal flow, treasury tiers, EIP-712 signing, storage schema, tech stack

The system is designed to solve a specific problem in agentic finance:

Most AI trading agents can generate signals and place trades.
Very few can prove:
- why a trade was taken
- what risk checks were passed
- whether the trade matched the original intent
- whether the agent deserves more capital after the outcome

This project turns those trust questions into the product itself.

---

## Core idea

The agent does not get unrestricted capital.

Instead:
1. A Research Agent compiles a market dossier.
2. A tribunal of agents debates the trade.
3. A Risk Officer checks whether the trade is allowed.
4. A Treasury Manager decides how much capital the agent is allowed to use.
5. The trade intent is signed and recorded.
6. Execution happens through Kraken CLI.
7. Outcome, validation, and reputation updates determine future capital access.

Capital is not assumed.
Capital is earned.

---

## MVP scope

This MVP is intentionally narrow.

### Trading scope
- One primary asset: BTC
- One exchange path: Kraken paper trading first
- One strategy style: mostly fundamental with light technical confirmation
- One holding horizon: intraday to 48 hours
- One directional decision space: long, short, or no-trade

### Trust scope
- Register agent identity
- Sign trade intents
- store validation artifacts
- record reputation signals
- connect outcomes to treasury tier updates

### Demo goal
Show one full end-to-end lifecycle:
- research dossier generated
- tribunal debate completed
- trade approved or rejected
- trade executed in paper mode
- validation artifact created
- reputation updated
- treasury tier adjusted

---

## Why this is different

This is not just a trading bot.

It is a trust-gated capital allocation system for autonomous finance.

The differentiators are:
- fundamental-first decision making
- a tribunal instead of a single opaque model
- signed trade intents
- validation artifacts for key checkpoints
- reputation-linked treasury control
- safety-first execution with watchdog and risk rules

---

## Product architecture

The system has a shared decision core and two output surfaces:

### 1. Trading surface
Uses Kraken CLI for:
- market data access
- account and position context
- paper trading
- order execution
- execution receipts

### 2. Trust surface
Uses ERC-8004-style registries for:
- agent identity
- validation requests and responses
- reputation signals
- portable trust history

---

## Agent roles

### Research Agent
Compiles the market dossier using:
- macro calendar
- major news events
- Fed / rate decisions
- open interest or positioning context
- seasonality bias
- regime classification
- summarized directional thesis

### Technical Signal Agent
Adds a light confirmation layer:
- higher timeframe trend filter
- volatility / ATR regime
- one timing trigger

This agent does not lead the trade.
It only confirms timing.

### Prosecutor Agent
Builds the bullish or bearish trade case.
Outputs:
- thesis
- direction
- catalyst
- invalidation

### Defense Agent
Argues why the trade should not happen.
Checks:
- event risk
- conflicting evidence
- stale data
- weak thesis
- poor technical confirmation

### Risk Officer Agent
Defines:
- size
- stop
- max loss
- treasury tier compliance
- rule-based vetoes

### Judge Agent
Makes the final decision:
- approve
- reject
- defer

### Treasury Manager
Controls how much capital the system is allowed to use.
Treasury access increases only after clean and validated performance.

### Execution Adapter
Submits and monitors orders through a pluggable adapter layer.
- **Mock mode**: simulated fills for testing (default)
- **Paper mode**: Kraken REST API with validate-only orders
- **Live mode**: Kraken REST API with real execution

Adapter is selected via `EXCHANGE_MODE` config.

### Trust Adapter
Creates signed artifacts and connects them to validation / reputation records.

### Watchdog / Auditor
Monitors liveness, incidents, and rule breaches:
- heartbeat tracking (30s timeout)
- daily drawdown detection
- execution mismatch detection
- blackout violation detection
- emergency stop capability

Incidents feed into reputation penalties and veto rules.

### Validation Engine
Runs 4 checkpoint types after each cycle:
- research completeness
- risk compliance
- execution integrity
- outcome integrity

Overall validation score (0–1) feeds into the reputation formula.

### Identity Registry
ERC-8004-style agent identity management:
- auto-registered on startup from wallet address
- local SQLite registry (production: on-chain contract)
- deterministic agent ID from wallet address

---

## Trade lifecycle

1. Refresh market and macro data
2. Build `ResearchDossier`
3. Build `TechnicalConfirmation`
4. Run Prosecutor and Defense
5. Run Risk Officer checks
6. Judge returns `approve`, `reject`, or `defer`
7. If approved:
   - fetch live ticker from market data adapter
   - create `TradeIntent`
   - sign intent (EIP-712)
   - submit order via execution adapter
   - record execution receipt
8. Create `OutcomeRecord`
9. Run watchdog health checks (heartbeat, drawdown, mismatch, blackout)
10. Run validation engine (4 checkpoints with evidence hashing)
11. Update reputation (with live validation score)
12. Update treasury tier

---

## Research-first strategy

The MVP is designed to be mostly fundamental.

A trade should only be considered when:
- a real fundamental thesis exists
- event risk is acceptable
- the timing layer agrees
- treasury and risk constraints allow it

### Example inputs
- upcoming FOMC, CPI, NFP, or major macro events
- recent Fed stance or policy tone
- high-impact risk-on / risk-off news
- open interest or positioning context
- day-of-week / month seasonality
- volatility regime
- trend context

### Example trade logic
- macro thesis says bullish BTC after event digestion
- news risk is acceptable
- open interest confirms risk participation
- seasonality is supportive or neutral
- higher timeframe trend agrees
- lower timeframe trigger confirms entry
- tribunal approves
- treasury tier determines size

---

## Treasury ladder

The system uses trust-gated capital tiers.

### Tier 0
Observe only.
No trading until setup and trust pipeline are healthy.

### Tier 1
Tiny size.
First live paper trades with strict constraints.

### Tier 2
Small size.
Unlocked after clean validated behavior.

### Tier 3
Moderate size.
Unlocked only after strong consistency, low drawdown, and no recent incidents.

### Demotion triggers
- missed watchdog heartbeat
- emergency cancel
- drawdown breach
- missing artifact
- invalid signature
- repeated low-quality validation scores

---

## Required schemas

The MVP should define these first:

- `ResearchDossier`
- `TechnicalConfirmation`
- `TribunalVerdict`
- `RiskCheck`
- `TradeIntent`
- `ExecutionReceipt`
- `OutcomeRecord`
- `ValidationRequestPayload`
- `ValidationResponsePayload`
- `ReputationSnapshot`
- `TreasuryTierSnapshot`
- `IncidentRecord`

---

## Suggested project structure

```txt
agents/
connectors/
schemas/
execution/
trust/
storage/
dashboard/
scripts/
docs/
tests/
```

---

## Suggested stack

### Backend
- Python
- FastAPI or lightweight API service
- scheduler for decision cycles
- SQLite first, Postgres later

### Trading
- Pluggable exchange adapters (mock / Kraken paper / Kraken live)
- Adapter protocols: `MarketDataAdapter` + `ExecutionAdapter`
- Kraken REST API with HMAC-SHA512 signing, retry, and dry-run

### Trust
- EIP-712 typed data signing
- Local identity registry first (ERC-8004 chain stub ready)
- 4-checkpoint validation engine with SHA-256 evidence hashing
- Reputation-linked treasury control

### Frontend
- simple dashboard for:
  - dossiers
  - verdicts
  - positions
  - validations
  - treasury tiers
  - incidents

---

## Priority order

### Phase 1
Mocked end-to-end loop
- hardcoded research scenarios
- deterministic tribunal
- mock trade intent
- mock execution receipt
- treasury updates

### Phase 2
Real paper-trading loop
- live market data
- Kraken CLI integration
- incident handling
- watchdog

### Phase 3
Trust layer
- identity registration
- typed data signatures
- validation artifacts
- reputation snapshots

### Phase 4
Demo polish
- dashboard
- build-in-public assets
- submission video
- public architecture docs

---

## Definition of done for MVP

The MVP is done when:
- a full research-to-verdict-to-execution flow works
- at least one approved and one rejected trade can be demonstrated
- signed intents exist
- validation artifacts exist
- treasury tiers update automatically
- dashboard shows the full trust trail for each trade

---

## Immediate next build goal

Implement the first mocked cycle:
- create schemas
- mocked Research Agent
- deterministic Prosecutor / Defense / Risk Officer / Judge
- treasury logic
- signed intent generation
- first dashboard page

Once this loop works, replace mocks with Kraken paper execution and ERC-8004 trust hooks.
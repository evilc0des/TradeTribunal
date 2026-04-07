# TODO

## Repo Setup
- [x] Create repository
- [x] Create branch strategy
- [x] Add `.gitignore`
- [x] Add `README.md`
- [x] Add `TODO.md`
- [x] Scaffold folder structure
- [x] Create environment configuration template (`.env.template`)
- [x] Add logging configuration (`logging_config.py` — structlog JSON)
- [x] Add local dev startup scripts (`scripts/dev.ps1`, `scripts/dev.sh`)

---

## Architecture
- [x] Create high-level architecture diagram (`docs/architecture.md`)
- [x] Define shared decision engine
- [x] Define execution adapter boundary
- [x] Define trust adapter boundary
- [x] Define watchdog boundary
- [x] Define internal event flow:
  - [x] Data refresh
  - [x] Research dossier creation
  - [x] Technical confirmation
  - [x] Tribunal review
  - [x] Treasury check
  - [x] Intent signing
  - [x] Execution
  - [x] Outcome recording
  - [x] Validation request
  - [x] Reputation update
- [x] Define run modes:
  - [x] Mock mode
  - [x] Paper-trade mode
  - [x] Demo mode (`exchange_mode: "demo"`, `scripts/seed_demo.py`)
- [x] Define scheduler cadence (`config.scheduler_interval_seconds`, default 300s)
- [x] Define manual override mode for testing (`config.manual_mode`)
- [x] Create lifecycle state machine (`execution/lifecycle.py` — `CycleState` enum + transition map)

---

## Agents
- [x] Finalize agent list
  - [x] Research Agent (`agents/research.py`)
  - [x] Technical Signal Agent (`agents/technical.py`)
  - [x] Prosecutor Agent (`agents/prosecutor.py`)
  - [x] Defense Agent (`agents/defense.py`)
  - [x] Risk Officer Agent (`agents/risk_officer.py`)
  - [x] Judge Agent (`agents/judge.py`)
  - [x] Treasury Manager (`trust/treasury.py`)
  - [x] Execution Clerk / Adapter (`execution/mock_executor.py`)
  - [x] Trust Adapter
  - [x] Watchdog / Auditor
- [x] Write responsibilities for each agent
- [x] Write input/output contract for each agent (`agents/base.py` — `AgentProtocol`)
- [x] Define deterministic fallback behavior
- [x] Add mock outputs for early testing (`agents/research_scenarios.py`)

---

## Research Agent
- [x] Define Research Agent objective
- [x] Define required inputs:
  - [x] Open interest
  - [x] News events
  - [x] Macro event calendar
  - [x] Fed decisions / rate events
  - [x] Seasonality
  - [x] Regime context
- [ ] Define optional inputs:
  - [ ] Funding or positioning metrics
  - [ ] Risk sentiment proxies
- [x] Define research workflow
- [ ] Build source-priority rules
- [x] Define stale-data handling
- [x] Define missing-data fallback behavior
- [x] Define macro blackout windows
- [x] Define news-risk scoring rules
- [x] Define regime labels (`schemas/enums.py` — `RegimeLabel`)
- [x] Define seasonality calculations
- [x] Create sample research scenarios (4 scenarios: bullish, bearish, blackout, conflicting)
- [x] Implement first mocked Research Agent
- [ ] Replace mock with live connectors later

---

## Technical Signal Agent
- [x] Define minimal technical layer
- [x] Select indicators:
  - [x] Higher-timeframe trend filter
  - [x] ATR / volatility filter
  - [x] One timing trigger
- [x] Define entry confirmation rules
- [x] Define invalidation rules
- [x] Define no-trade conditions
- [x] Create `technical_confirmation` output format (`schemas/technical.py`)
- [x] Add mock signal generator (4 matching scenarios)
- [ ] Add replay support for historical candles

---

## Schemas
- [x] Create schema directory
- [x] Define `ResearchDossier` (`schemas/research.py`)
- [x] Define `TechnicalConfirmation` (`schemas/technical.py`)
- [x] Define `TribunalVerdict` (`schemas/tribunal.py` — `TribunalTranscript`, `JudgeVerdict`)
- [x] Define `RiskCheck` (`schemas/tribunal.py` — `RiskAssessment`)
- [x] Define `TradeIntent` (`schemas/trade.py`)
- [x] Define `ExecutionReceipt` (`schemas/trade.py`)
- [x] Define `OutcomeRecord` (`schemas/outcome.py`)
- [x] Define `ValidationRequestPayload` (`schemas/trust.py`)
- [x] Define `ValidationResponsePayload` (`schemas/trust.py`)
- [x] Define `ReputationSnapshot` (`schemas/trust.py`)
- [x] Define `TreasuryTierSnapshot` (`schemas/treasury.py`)
- [x] Define `IncidentRecord` (`schemas/treasury.py`)
- [x] Add JSON schema validation (Pydantic v2)
- [ ] Add versioning for schemas

---

## Tribunal Logic
- [x] Define tribunal flow
- [x] Define verdict types:
  - [x] Approve
  - [x] Reject
  - [x] Defer
- [x] Define Prosecutor output:
  - [x] Thesis
  - [x] Direction
  - [x] Catalyst
  - [x] Invalidation
- [x] Define Defense output:
  - [x] Counterarguments
  - [x] Data quality objections
  - [x] Event-risk objections
  - [x] Delay / reject recommendation
- [x] Define Risk Officer output:
  - [x] Position size
  - [x] Stop
  - [x] Max loss
  - [x] Treasury tier check
  - [x] Daily risk check
- [x] Define Judge output:
  - [x] Final verdict
  - [x] Reasoning summary
  - [x] Required conditions
- [x] Define hard veto rules (`execution/veto_rules.py`):
  - [x] Missing mandatory research fields
  - [x] Major macro event blackout active
  - [x] News risk too high
  - [x] Watchdog unhealthy
  - [x] Daily drawdown breached
  - [x] Validation backlog unresolved (`check_validation_backlog()`)
- [x] Implement deterministic tribunal engine (`execution/tribunal.py`)
- [ ] Add LLM-assisted reasoning layer later if needed
- [x] Build transcript generator for dashboard

---

## Treasury Manager
- [x] Define treasury philosophy: capital must be earned
- [x] Create treasury ladder:
  - [x] Tier 0: observe only
  - [x] Tier 1: tiny size (0.001 BTC, $50/day, $25/trade)
  - [x] Tier 2: small size (0.005 BTC, $150/day, $75/trade)
  - [x] Tier 3: moderate size (0.01 BTC, $300/day, $150/trade)
- [x] Define promotion conditions (>=5 trades, score >=60, win rate >=55%, drawdown <=10%)
- [x] Define demotion conditions (score <30, drawdown >10%, critical incidents)
- [x] Define freeze conditions (≥2 CRITICAL incidents/24h → auto-freeze, manual freeze/unfreeze)
- [x] Define incident penalties:
  - [x] Missed heartbeat (medium — 5 pts)
  - [x] Emergency cancel
  - [x] Stop override
  - [x] Missing artifact
  - [x] Invalid signature
- [x] Define risk sizing per tier
- [x] Define daily loss cap
- [x] Define per-trade max loss
- [x] Implement treasury update function (`trust/treasury.py` — `TreasuryManager.update_tier()`)
- [x] Create treasury audit log (stored in DB)

---

## Exchange Integration
- [x] Make system exchange-agnostic (provider-based config)
- [x] Add `exchange_provider` config field (`"binance"`, `"kraken"`)
- [x] Add generic `exchange_api_key` / `exchange_api_secret` fields
- [x] Add `exchange_quote_currency` field (configurable per exchange)
- [x] Update adapter factory to route by provider

### Binance
- [x] Implement `BinanceMarketDataAdapter` (spot + futures)
- [x] Implement `BinanceExecutionAdapter` (spot + futures)
- [x] HMAC-SHA256 signature generation
- [x] Spot base URL (`api.binance.com`)
- [x] Futures base URL (`fapi.binance.com`)
- [x] Paper mode via testnet URLs (`testnet.binance.vision`, `testnet.binancefuture.com`)
- [x] `binance_trading_mode` config (`"spot"` | `"futures"`)
- [x] Dry-run fallback to mock adapters
- [x] Retry logic with exponential backoff
- [ ] Add first end-to-end paper trade test (Binance testnet)

### Kraken (legacy, kept for non-India users)
- [ ] Install Kraken CLI
- [ ] Verify installation locally
- [ ] Configure API access
- [ ] Test read-only account connectivity
- [ ] Set up paper trading mode
- [x] Decide integration style:
  - [ ] CLI wrapper
  - [ ] MCP integration
  - [x] Hybrid with feature flag (`config.exchange_mode`: mock/paper/live)
- [x] Build market data wrapper (`connectors/exchange.py` — `MarketDataAdapter` protocol):
  - [x] Ticker
  - [x] OHLC
  - [x] Balances
  - [x] Orders
  - [x] Positions
- [x] Build execution wrapper (`connectors/exchange.py` — `ExecutionAdapter` protocol):
  - [x] Place order
  - [x] Cancel order
  - [x] Fetch order status
  - [x] Fetch fills
  - [x] Fetch open positions
- [x] Normalize CLI responses to internal models (`schemas/market.py`)
- [x] Add structured logging for all executions
- [x] Add retry rules (exponential backoff in `connectors/kraken.py`)
- [x] Add timeout handling
- [x] Add dry-run mode
- [ ] Add first end-to-end paper trade test

---

## Safety and Watchdog
- [x] Implement watchdog service (`execution/watchdog.py` — `WatchdogService`)
- [x] Define heartbeat frequency (30s default)
- [x] Define liveness failure behavior (heartbeat timeout → incident)
- [x] Add emergency stop flag (`watchdog.emergency_stop()`)
- [x] Add cancel-all / dead-man protection logic (`emergency_cancel_all()`, dead-man switch at 3×heartbeat)
- [x] Add risk breach triggers:
  - [x] Daily drawdown limit (`check_drawdown()`)
  - [x] Position size breach
  - [x] Event blackout violation (`check_blackout_violation()`)
  - [x] Execution mismatch (`check_execution_mismatch()`)
- [x] Log all incidents
- [x] Feed incidents into treasury demotion rules (veto rules + orchestrator wiring)

---

## ERC-8004
- [x] Choose chain: Base Sepolia (chain ID 84532)
- [x] Set up wallet (`trust/wallet.py` — ephemeral or persistent)
- [x] Decide EOA-first vs contract-wallet-first approach (EOA-first with local registry)
- [x] Define chain-id configuration (`config.py` — `chain_id`)
- [x] Create Agent Registration JSON (`trust/identity.py` — `AgentIdentity` dataclass)
- [x] Add agent metadata:
  - [x] Name
  - [x] Description
  - [x] Capabilities
  - [ ] Endpoints
  - [x] Wallet
  - [x] Status
  - [ ] Trust mechanisms
- [x] Mint/register agent identity (`trust/local_registry.py` — auto-register on startup)
- [x] Define reputation strategy (live validation_score → reputation formula)
- [x] Define validation strategy (`trust/validation.py` — 4-checkpoint engine)
- [x] Map local trade lifecycle to on-chain events (orchestrator attestation after each cycle)
- [x] Add local-to-chain ID mapping (`trust/local_registry.py` — `generate_agent_id()`)
- [x] Implement on-chain registry (`trust/chain_registry.py` — `ChainIdentityRegistry` via web3.py)
- [x] Write Solidity contract (`contracts/src/AgentRegistry.sol` — Ownable, register/update/attest)
- [x] Write Solidity tests (`contracts/test/AgentRegistry.t.sol` — 14 tests)
- [x] Write deploy script (`contracts/script/Deploy.s.sol`)
- [x] Deploy AgentRegistry to Base Sepolia (`0xDE0d870C73007A0A148808dAD7702BcFd94d3506`)
- [x] Add dual-mode startup (`main.py` — `identity_mode`: local/chain)
- [x] Add chain utility helpers (`trust/chain_utils.py` — get_web3, send_tx, load_abi)
- [x] Add API identity endpoints (`GET /api/identity/{agent_id}`, `GET /api/identity/{agent_id}/attestations`)

---

## Signatures and Typed Data
- [x] Define EIP-712 domain (`TradeTribunal v1`)
- [x] Define typed data for `TradeIntent`
- [ ] Define typed data for attestations
- [x] Implement signing flow (`trust/signing.py` — `sign_intent()`)
- [x] Implement verification flow (`trust/signing.py` — `verify_intent()`)
- [x] Add chain-id binding
- [ ] Plan EIP-1271 compatibility
- [x] Add signature tests (`tests/test_signing.py`)
- [x] Add invalid-signature test cases (wrong address rejection)

---

## Validation and Reputation
- [x] Define validation checkpoints:
  - [x] Research completeness
  - [x] Risk compliance
  - [x] Execution integrity
  - [x] Outcome integrity
- [ ] Define validator roles
- [x] Implement validation request creation (`trust/validation.py` — `create_request()`)
- [x] Implement evidence hash creation (SHA-256 evidence hashing)
- [x] Implement response ingestion (`self_validate()` → `ValidationResponsePayload`)
- [x] Normalize validator scores (checkpoint scores 0.0-1.0)
- [x] Define reputation formula (`trust/reputation.py`):
  - [x] PnL contribution (30%)
  - [x] Drawdown penalty (20%)
  - [x] Validation quality contribution (20%)
  - [x] Incident penalty (15%)
  - [x] Consistency bonus (15%)
- [x] Implement reputation snapshots
- [x] Implement treasury-tier updates from reputation changes

---

## Storage
- [x] Choose DB: SQLite (async via aiosqlite)
- [x] Create storage models (`storage/models.py` — 10 ORM models)
- [x] Define tables / collections:
  - [x] agents (`AgentIdentityRecord`)
  - [x] research_dossiers
  - [x] technical_confirmations
  - [x] tribunal_verdicts
  - [x] trade_intents
  - [x] risk_checks (via tribunal transcript)
  - [x] executions (execution_receipts)
  - [x] outcomes
  - [x] validations (`ValidationRecord`)
  - [x] reputation_snapshots
  - [x] treasury_tiers
  - [x] incidents
  - [ ] public_updates
- [ ] Add artifact storage strategy
- [ ] Add hashing strategy for evidence files
- [ ] Add replayable event log
- [ ] Add audit log format

---

## Dashboard
- [x] Choose dashboard stack (React 19 + Vite + TypeScript + Tailwind CSS v4)
- [x] Build overview page (`dashboard/src/pages/Overview.tsx`)
- [x] Build trade detail page with tribunal transcript (`dashboard/src/pages/TradeDetail.tsx`)
- [x] Build treasury ladder page (`dashboard/src/pages/Treasury.tsx`)
- [x] Build analytics page (`dashboard/src/pages/Analytics.tsx`)
- [x] Build validation feed (in Treasury page)
- [x] Build incidents panel (in Treasury page)
- [ ] Build research dossier page
- [ ] Build live positions page
- [ ] Build reputation history page
- [x] Show for each trade:
  - [x] Thesis
  - [x] Direction
  - [x] Verdict
  - [x] Size
  - [x] Intent hash
  - [x] Execution result
  - [x] Validator score
  - [x] Reputation impact
- [x] Add demo scenario selector

---

## Demo Scenarios
- [x] Create approved trade scenario (bullish — post-FOMC dovish)
- [x] Create rejected trade due to macro blackout (blackout — NFP imminent)
- [x] Create deferred trade due to conflicting evidence (conflicting — mixed ECB)
- [x] Create approved short scenario (bearish — hawkish CPI)
- [x] Create treasury promotion scenario (`promotion` — strong retail + dovish)
- [x] Create treasury demotion scenario (`demotion` — flash crash + CRITICAL incident)
- [x] Create execution failure scenario (`exec_failure` — quiet session, adapter simulates failure)
- [x] Create missing-data scenario (`missing_data` — empty thesis → veto)
- [ ] Create public demo script

---

## Testing
- [x] Add unit tests for schemas (`tests/test_schemas.py` — 20 tests)
- [x] Add unit tests for tribunal logic (`tests/test_tribunal.py` — 7 tests)
- [x] Add unit tests for treasury rules (`tests/test_treasury.py` — 13 tests)
- [x] Add unit tests for signature verification (`tests/test_signing.py` — 5 tests)
- [x] Add unit tests for veto rules (`tests/test_veto_rules.py` — 12 tests)
- [x] Add integration tests for orchestrator (`tests/test_orchestrator.py` — 5 tests)
- [x] Add unit tests for exchange adapters (`tests/test_exchange_adapter.py` — 10 tests)
- [x] Add unit tests for watchdog (`tests/test_watchdog.py` — 11 tests)
- [x] Add unit tests for validation engine (`tests/test_validation.py` — 14 tests)
- [x] Add unit tests for identity registry (`tests/test_identity.py` — 10 tests)
- [x] Add unit tests for chain registry (`tests/test_chain_registry.py` — 15 tests, mocked web3)
- [ ] Add integration tests for execution wrapper
- [ ] Add integration tests for paper trading loop
- [ ] Add integration tests for validation artifact creation
- [ ] Add failure tests:
  - [ ] Missing research fields
  - [x] Invalid signature (test_signing.py — reject wrong address)
  - [ ] Kraken execution failure
  - [ ] Duplicate trade intent
  - [ ] Watchdog timeout
  - [x] Event blackout breach (test_tribunal.py + test_veto_rules.py)
- [x] Add fixture data for sample research cases (`agents/research_scenarios.py`)
- [ ] Add regression tests for known edge cases

---

## Documentation
- [x] API reference (`docs/api.md`)
- [x] Architecture documentation (`docs/architecture.md`)
- [x] README quickstart section
- [ ] Create architecture graphic (visual diagram)
- [ ] Create daily build log format

---

## Build-in-Public
- [ ] Create public repo structure
- [x] Add polished README sections:
  - [x] Problem
  - [x] Solution
  - [x] Architecture
  - [x] Trust model
  - [x] Risk controls
  - [x] Demo flow
- [ ] Create architecture graphic
- [ ] Create daily build log format
- [ ] Create X / LinkedIn posting template
- [ ] Publish milestone update 1
- [ ] Publish milestone update 2
- [ ] Publish milestone update 3
- [ ] Prepare final demo recording
- [ ] Prepare final submission write-up

---

## P0 - Immediate Next Tasks — COMPLETE
- [x] Write README one-pager
- [x] Freeze MVP scope
- [x] Scaffold repo structure
- [ ] Install and test Kraken CLI
- [x] Define first schemas:
  - [x] `ResearchDossier`
  - [x] `TribunalVerdict`
  - [x] `TradeIntent`
  - [x] `ExecutionReceipt`
- [x] Implement mocked Research Agent with sample macro scenarios
- [x] Implement deterministic Prosecutor / Defense / Risk Officer / Judge
- [x] Run first mocked tribunal cycle
- [x] Add treasury tier logic
- [x] Add intent signing
- [x] Build first dashboard page
- [x] Add API backend (FastAPI)
- [x] Add storage layer (SQLAlchemy async + SQLite)
- [x] Add test suite (57 tests passing)
- [x] Write API and architecture docs

---

## P1 - After First End-to-End Loop
- [ ] Replace mock market data with live market connector
- [ ] Replace mock execution with paper execution
- [x] Add watchdog and incident tracking
- [x] Add ERC-8004 identity registration (Base Sepolia — AgentRegistry.sol deployed)
- [x] Add validation requests and response handling
- [x] Add reputation updates (on-chain attestation via orchestrator)
- [x] Add second dashboard iteration (Treasury, TradeDetail, Analytics, Overview)
- [ ] Add demo scenarios

---

## P2 - Final Polish
- [ ] Improve tribunal reasoning quality
- [ ] Add richer research inputs
- [ ] Improve reputation formula
- [ ] Add public evidence artifacts
- [ ] Improve visuals and demo UX
- [ ] Prepare final submission package

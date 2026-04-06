# TODO

## Repo Setup
- [x] Create repository
- [x] Create branch strategy
- [ ] Add `.gitignore`
- [x] Add `README.md`
- [x] Add `TODO.md`
- [x] Scaffold folder structure
- [ ] Create environment configuration template
- [ ] Add logging configuration
- [ ] Add local dev startup scripts

---

## Architecture
- [ ] Create high-level architecture diagram
- [ ] Define shared decision engine
- [ ] Define execution adapter boundary
- [ ] Define trust adapter boundary
- [ ] Define watchdog boundary
- [ ] Define internal event flow:
  - [ ] Data refresh
  - [ ] Research dossier creation
  - [ ] Technical confirmation
  - [ ] Tribunal review
  - [ ] Treasury check
  - [ ] Intent signing
  - [ ] Execution
  - [ ] Outcome recording
  - [ ] Validation request
  - [ ] Reputation update
- [ ] Define run modes:
  - [ ] Mock mode
  - [ ] Paper-trade mode
  - [ ] Demo mode
- [ ] Define scheduler cadence
- [ ] Define manual override mode for testing
- [ ] Create lifecycle state machine

---

## Agents
- [ ] Finalize agent list
  - [ ] Research Agent
  - [ ] Technical Signal Agent
  - [ ] Prosecutor Agent
  - [ ] Defense Agent
  - [ ] Risk Officer Agent
  - [ ] Judge Agent
  - [ ] Treasury Manager
  - [ ] Execution Clerk / Adapter
  - [ ] Trust Adapter
  - [ ] Watchdog / Auditor
- [ ] Write responsibilities for each agent
- [ ] Write input/output contract for each agent
- [ ] Define deterministic fallback behavior
- [ ] Add mock outputs for early testing

---

## Research Agent
- [ ] Define Research Agent objective
- [ ] Define required inputs:
  - [ ] Open interest
  - [ ] News events
  - [ ] Macro event calendar
  - [ ] Fed decisions / rate events
  - [ ] Seasonality
  - [ ] Regime context
- [ ] Define optional inputs:
  - [ ] Funding or positioning metrics
  - [ ] Risk sentiment proxies
- [ ] Define research workflow
- [ ] Build source-priority rules
- [ ] Define stale-data handling
- [ ] Define missing-data fallback behavior
- [ ] Define macro blackout windows
- [ ] Define news-risk scoring rules
- [ ] Define regime labels
- [ ] Define seasonality calculations
- [ ] Create sample research scenarios
- [ ] Implement first mocked Research Agent
- [ ] Replace mock with live connectors later

---

## Technical Signal Agent
- [ ] Define minimal technical layer
- [ ] Select indicators:
  - [ ] Higher-timeframe trend filter
  - [ ] ATR / volatility filter
  - [ ] One timing trigger
- [ ] Define entry confirmation rules
- [ ] Define invalidation rules
- [ ] Define no-trade conditions
- [ ] Create `technical_confirmation` output format
- [ ] Add mock signal generator
- [ ] Add replay support for historical candles

---

## Schemas
- [ ] Create schema directory
- [ ] Define `ResearchDossier`
- [ ] Define `TechnicalConfirmation`
- [ ] Define `TribunalVerdict`
- [ ] Define `RiskCheck`
- [ ] Define `TradeIntent`
- [ ] Define `ExecutionReceipt`
- [ ] Define `OutcomeRecord`
- [ ] Define `ValidationRequestPayload`
- [ ] Define `ValidationResponsePayload`
- [ ] Define `ReputationSnapshot`
- [ ] Define `TreasuryTierSnapshot`
- [ ] Define `IncidentRecord`
- [ ] Add JSON schema validation
- [ ] Add versioning for schemas

---

## Tribunal Logic
- [ ] Define tribunal flow
- [ ] Define verdict types:
  - [ ] Approve
  - [ ] Reject
  - [ ] Defer
- [ ] Define Prosecutor output:
  - [ ] Thesis
  - [ ] Direction
  - [ ] Catalyst
  - [ ] Invalidation
- [ ] Define Defense output:
  - [ ] Counterarguments
  - [ ] Data quality objections
  - [ ] Event-risk objections
  - [ ] Delay / reject recommendation
- [ ] Define Risk Officer output:
  - [ ] Position size
  - [ ] Stop
  - [ ] Max loss
  - [ ] Treasury tier check
  - [ ] Daily risk check
- [ ] Define Judge output:
  - [ ] Final verdict
  - [ ] Reasoning summary
  - [ ] Required conditions
- [ ] Define hard veto rules:
  - [ ] Missing mandatory research fields
  - [ ] Major macro event blackout active
  - [ ] News risk too high
  - [ ] Watchdog unhealthy
  - [ ] Daily drawdown breached
  - [ ] Validation backlog unresolved
- [ ] Implement deterministic tribunal engine
- [ ] Add LLM-assisted reasoning layer later if needed
- [ ] Build transcript generator for dashboard

---

## Treasury Manager
- [ ] Define treasury philosophy: capital must be earned
- [ ] Create treasury ladder:
  - [ ] Tier 0: observe only
  - [ ] Tier 1: tiny size
  - [ ] Tier 2: small size
  - [ ] Tier 3: moderate size
- [ ] Define promotion conditions
- [ ] Define demotion conditions
- [ ] Define freeze conditions
- [ ] Define incident penalties:
  - [ ] Missed heartbeat
  - [ ] Emergency cancel
  - [ ] Stop override
  - [ ] Missing artifact
  - [ ] Invalid signature
- [ ] Define risk sizing per tier
- [ ] Define daily loss cap
- [ ] Define per-trade max loss
- [ ] Implement treasury update function
- [ ] Create treasury audit log

---

## Kraken Integration
- [ ] Install Kraken CLI
- [ ] Verify installation locally
- [ ] Configure API access
- [ ] Test read-only account connectivity
- [ ] Set up paper trading mode
- [ ] Decide integration style:
  - [ ] CLI wrapper
  - [ ] MCP integration
  - [ ] Hybrid with feature flag
- [ ] Build market data wrapper:
  - [ ] Ticker
  - [ ] OHLC
  - [ ] Balances
  - [ ] Orders
  - [ ] Positions
- [ ] Build execution wrapper:
  - [ ] Place order
  - [ ] Cancel order
  - [ ] Fetch order status
  - [ ] Fetch fills
  - [ ] Fetch open positions
- [ ] Normalize CLI responses to internal models
- [ ] Add structured logging for all executions
- [ ] Add retry rules
- [ ] Add timeout handling
- [ ] Add dry-run mode
- [ ] Add first end-to-end paper trade test

---

## Safety and Watchdog
- [ ] Implement watchdog service
- [ ] Define heartbeat frequency
- [ ] Define liveness failure behavior
- [ ] Add emergency stop flag
- [ ] Add cancel-all / dead-man protection logic
- [ ] Add risk breach triggers:
  - [ ] Daily drawdown limit
  - [ ] Position size breach
  - [ ] Event blackout violation
  - [ ] Execution mismatch
- [ ] Log all incidents
- [ ] Feed incidents into treasury demotion rules

---

## ERC-8004
- [ ] Choose chain: testnet or L2
- [ ] Set up wallet
- [ ] Decide EOA-first vs contract-wallet-first approach
- [ ] Define chain-id configuration
- [ ] Create Agent Registration JSON
- [ ] Add agent metadata:
  - [ ] Name
  - [ ] Description
  - [ ] Capabilities
  - [ ] Endpoints
  - [ ] Wallet
  - [ ] Status
  - [ ] Trust mechanisms
- [ ] Mint/register agent identity
- [ ] Define reputation strategy
- [ ] Define validation strategy
- [ ] Map local trade lifecycle to on-chain events
- [ ] Add local-to-chain ID mapping

---

## Signatures and Typed Data
- [ ] Define EIP-712 domain
- [ ] Define typed data for `TradeIntent`
- [ ] Define typed data for attestations
- [ ] Implement signing flow
- [ ] Implement verification flow
- [ ] Add chain-id binding
- [ ] Plan EIP-1271 compatibility
- [ ] Add signature tests
- [ ] Add invalid-signature test cases

---

## Validation and Reputation
- [ ] Define validation checkpoints:
  - [ ] Research completeness
  - [ ] Risk compliance
  - [ ] Execution integrity
  - [ ] Outcome integrity
- [ ] Define validator roles
- [ ] Implement validation request creation
- [ ] Implement evidence hash creation
- [ ] Implement response ingestion
- [ ] Normalize validator scores
- [ ] Define reputation formula:
  - [ ] PnL contribution
  - [ ] Drawdown penalty
  - [ ] Validation quality contribution
  - [ ] Incident penalty
  - [ ] Consistency bonus
- [ ] Implement reputation snapshots
- [ ] Implement treasury-tier updates from reputation changes

---

## Storage
- [ ] Choose DB: SQLite or Postgres
- [ ] Create storage models
- [ ] Define tables / collections:
  - [ ] agents
  - [ ] research_dossiers
  - [ ] technical_confirmations
  - [ ] tribunal_verdicts
  - [ ] trade_intents
  - [ ] risk_checks
  - [ ] executions
  - [ ] outcomes
  - [ ] validations
  - [ ] reputation_snapshots
  - [ ] treasury_tiers
  - [ ] incidents
  - [ ] public_updates
- [ ] Add artifact storage strategy
- [ ] Add hashing strategy for evidence files
- [ ] Add replayable event log
- [ ] Add audit log format

---

## Dashboard
- [ ] Choose dashboard stack
- [ ] Build overview page
- [ ] Build research dossier page
- [ ] Build tribunal transcript page
- [ ] Build trade history page
- [ ] Build live positions page
- [ ] Build treasury ladder page
- [ ] Build validation feed page
- [ ] Build reputation history page
- [ ] Build incidents page
- [ ] Show for each trade:
  - [ ] Thesis
  - [ ] Direction
  - [ ] Verdict
  - [ ] Size
  - [ ] Intent hash
  - [ ] Execution result
  - [ ] Validator score
  - [ ] Reputation impact
- [ ] Add demo scenario selector

---

## Demo Scenarios
- [ ] Create approved trade scenario
- [ ] Create rejected trade due to macro blackout
- [ ] Create deferred trade due to conflicting evidence
- [ ] Create treasury promotion scenario
- [ ] Create treasury demotion scenario
- [ ] Create execution failure scenario
- [ ] Create missing-data scenario
- [ ] Create public demo script

---

## Testing
- [ ] Add unit tests for schemas
- [ ] Add unit tests for tribunal logic
- [ ] Add unit tests for treasury rules
- [ ] Add unit tests for signature verification
- [ ] Add integration tests for execution wrapper
- [ ] Add integration tests for paper trading loop
- [ ] Add integration tests for validation artifact creation
- [ ] Add failure tests:
  - [ ] Missing research fields
  - [ ] Invalid signature
  - [ ] Kraken execution failure
  - [ ] Duplicate trade intent
  - [ ] Watchdog timeout
  - [ ] Event blackout breach
- [ ] Add fixture data for sample research cases
- [ ] Add regression tests for known edge cases

---

## Build-in-Public
- [ ] Create public repo structure
- [ ] Add polished README sections:
  - [ ] Problem
  - [ ] Solution
  - [ ] Architecture
  - [ ] Trust model
  - [ ] Risk controls
  - [ ] Demo flow
- [ ] Create architecture graphic
- [ ] Create daily build log format
- [ ] Create X / LinkedIn posting template
- [ ] Publish milestone update 1
- [ ] Publish milestone update 2
- [ ] Publish milestone update 3
- [ ] Prepare final demo recording
- [ ] Prepare final submission write-up

---

## P0 - Immediate Next Tasks
- [ ] Write README one-pager
- [ ] Freeze MVP scope
- [ ] Scaffold repo structure
- [ ] Install and test Kraken CLI
- [ ] Define first schemas:
  - [ ] `ResearchDossier`
  - [ ] `TribunalVerdict`
  - [ ] `TradeIntent`
  - [ ] `ExecutionReceipt`
- [ ] Implement mocked Research Agent with sample macro scenarios
- [ ] Implement deterministic Prosecutor / Defense / Risk Officer / Judge
- [ ] Run first mocked tribunal cycle
- [ ] Add treasury tier logic
- [ ] Add intent signing
- [ ] Build first dashboard page

---

## P1 - After First End-to-End Loop
- [ ] Replace mock market data with live market connector
- [ ] Replace mock execution with Kraken paper execution
- [ ] Add watchdog and incident tracking
- [ ] Add ERC-8004 identity registration
- [ ] Add validation requests and response handling
- [ ] Add reputation updates
- [ ] Add second dashboard iteration
- [ ] Add demo scenarios

---

## P2 - Final Polish
- [ ] Improve tribunal reasoning quality
- [ ] Add richer research inputs
- [ ] Improve reputation formula
- [ ] Add public evidence artifacts
- [ ] Improve visuals and demo UX
- [ ] Prepare final submission package
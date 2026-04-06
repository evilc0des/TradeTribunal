# API Reference

Base URL: `http://localhost:3000/api`

---

## POST `/cycle/run`

Execute one complete trade cycle — research, tribunal debate, optional execution, and trust updates.

### Request

```json
{
  "scenario": "bullish"
}
```

| Field | Type | Required | Values |
|-------|------|----------|--------|
| `scenario` | string | yes | `bullish`, `bearish`, `blackout`, `conflicting` |

### Response `200`

```json
{
  "cycle_id": "cycle-a1b2c3d4e5f6",
  "scenario": "bullish",
  "final_verdict": "approve",
  "research_dossier": { ... },
  "technical_confirmation": { ... },
  "tribunal_transcript": { ... },
  "trade_intent": { ... },
  "execution_receipt": { ... },
  "outcome": { ... },
  "reputation": { ... },
  "treasury_snapshot": { ... },
  "validation": { ... },
  "errors": [],
  "timestamp": "2026-04-06T12:00:00Z"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `cycle_id` | string | Unique cycle identifier |
| `scenario` | string | Scenario that was run |
| `final_verdict` | string | `approve`, `reject`, or `defer` |
| `research_dossier` | object | Full market analysis from the Research Agent |
| `technical_confirmation` | object | Technical timing confirmation |
| `tribunal_transcript` | object | Full debate record (prosecutor, defense, risk, judge) |
| `trade_intent` | object \| null | EIP-712 signed trade instruction. `null` if rejected/deferred |
| `execution_receipt` | object \| null | Exchange fill details. `null` if not executed |
| `outcome` | object \| null | Final P&L and exit details. `null` if not executed |
| `reputation` | object \| null | Updated reputation scores |
| `treasury_snapshot` | object \| null | Updated treasury tier and limits |
| `validation` | object \| null | Validation result with checkpoint scores and overall score |
| `errors` | string[] | Any errors during execution or persistence |
| `timestamp` | string | ISO 8601 timestamp |

### Scenario Behavior

| Scenario | Expected Verdict | Why |
|----------|-----------------|-----|
| `bullish` | APPROVE | Strong post-FOMC dovish thesis, high confidence (0.82), technical confirms |
| `bearish` | APPROVE (short) | Hawkish CPI surprise, high confidence (0.78), technical confirms bearish |
| `blackout` | REJECT (vetoed) | NFP imminent blackout + extreme news risk (0.85) triggers hard veto |
| `conflicting` | REJECT or DEFER | Mixed ECB signals, low confidence (0.40), stale data, no confirmation |

---

## GET `/trades`

List all completed trade cycles, newest first.

### Response `200`

```json
[
  {
    "cycle_id": "cycle-a1b2c3d4e5f6",
    "scenario": "bullish",
    "final_verdict": "approve",
    "timestamp": "2026-04-06T12:00:00Z"
  }
]
```

---

## GET `/trades/{cycle_id}`

Get full details for a single cycle, including the tribunal transcript.

### Parameters

| Param | Type | Description |
|-------|------|-------------|
| `cycle_id` | path, string | The cycle ID to look up |

### Response `200`

Returns the full cycle record with `raw_json` containing the complete `CycleResult` payload.

### Response `404`

```json
{ "detail": "Cycle not found" }
```

---

## GET `/treasury`

Get the current treasury tier and capital limits.

### Response `200`

```json
{
  "current_tier": "tier_1",
  "max_position_size": 0.001,
  "daily_loss_cap": 50.0,
  "per_trade_max_loss": 25.0,
  "promotion_progress": 0.0,
  "demotion_risk": 0.0
}
```

| Field | Type | Description |
|-------|------|-------------|
| `current_tier` | string | `tier_0` through `tier_3` |
| `max_position_size` | float | Maximum BTC position size allowed |
| `daily_loss_cap` | float | Maximum daily loss in USD |
| `per_trade_max_loss` | float | Maximum loss per trade in USD |
| `promotion_progress` | float | Progress toward next tier (0–1) |
| `demotion_risk` | float | Risk of demotion (0–1) |

---

## GET `/reputation`

Get reputation scoring history.

### Query Parameters

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int | 20 | Max records to return (1–100) |

### Response `200`

```json
[
  {
    "id": "rep-...",
    "agent_id": "trade_tribunal_v1",
    "total_score": 62.5,
    "pnl_score": 70.0,
    "drawdown_penalty": 5.0,
    "validation_score": 50.0,
    "incident_penalty": 0.0,
    "consistency_bonus": 80.0,
    "trades_count": 3,
    "win_rate": 0.67,
    "max_drawdown_pct": 0.01,
    "timestamp": "2026-04-06T12:00:00Z"
  }
]
```

---

## GET `/incidents`

List recorded incidents (policy violations, breaches, system failures).

### Query Parameters

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int | 50 | Max records to return (1–200) |

### Response `200`

```json
[
  {
    "id": "inc-...",
    "type": "drawdown_breach",
    "severity": "high",
    "description": "Daily drawdown exceeded 10%",
    "penalty": 15.0,
    "resolved": false,
    "timestamp": "2026-04-06T12:00:00Z"
  }
]
```

---

## GET `/health`

System health check.

### Response `200`

```json
{
  "status": "ok",
  "treasury_tier": "tier_1",
  "can_trade": true,
  "total_outcomes": 5,
  "total_incidents": 0,
  "watchdog_healthy": true
}
```

---

## GET `/watchdog/status`

Get detailed watchdog health status.

### Response `200`

```json
{
  "healthy": true,
  "heartbeat_ok": true,
  "last_heartbeat": "2026-04-07T12:00:00Z",
  "active_incidents": 0,
  "emergency_stopped": false
}
```

---

## POST `/incidents/{incident_id}/resolve`

Mark an incident as resolved.

### Parameters

| Param | Type | Description |
|-------|------|-------------|
| `incident_id` | path, string | The incident ID to resolve |

### Response `200`

```json
{ "status": "resolved", "incident_id": "inc-..." }
```

---

## GET `/validations`

List validation records, newest first.

### Query Parameters

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int | 50 | Max records to return (1–200) |

### Response `200`

```json
[
  {
    "id": "val-...",
    "cycle_id": "cycle-a1b2c3d4e5f6",
    "overall_score": 1.0,
    "checkpoints_passed": 4,
    "checkpoints_total": 4,
    "timestamp": "2026-04-07T12:00:00Z"
  }
]
```

---

## GET `/validations/{cycle_id}`

Get full validation details for a cycle, including checkpoint-level data.

### Parameters

| Param | Type | Description |
|-------|------|-------------|
| `cycle_id` | path, string | The cycle ID to look up |

### Response `200`

```json
{
  "id": "val-...",
  "cycle_id": "cycle-a1b2c3d4e5f6",
  "overall_score": 1.0,
  "request": {
    "trade_intent_id": "intent-...",
    "checkpoints": [ ... ]
  },
  "response": {
    "overall_score": 1.0,
    "checkpoint_scores": { ... },
    "comments": "All validation checkpoints passed"
  },
  "timestamp": "2026-04-07T12:00:00Z"
}
```

---

## GET `/trades/{cycle_id}/full`

Get fully hydrated trade cycle with all linked artifacts (research, technical, transcript, intent, receipt, outcome, validation).

### Parameters

| Param | Type | Description |
|-------|------|-------------|
| `cycle_id` | path, string | The cycle ID to look up |

### Response `200`

```json
{
  "cycle_id": "cycle-...",
  "scenario": "bullish",
  "final_verdict": "approve",
  "timestamp": "2026-04-07T12:00:00Z",
  "research_dossier": { ... },
  "technical_confirmation": { ... },
  "tribunal_transcript": { ... },
  "trade_intent": { ... },
  "execution_receipt": { ... },
  "outcome": { ... },
  "validation": {
    "overall_score": 1.0,
    "request": { ... },
    "response": { ... }
  }
}
```

---

## GET `/treasury/tier-history`

Get historical treasury tier snapshots.

### Query Parameters

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `limit` | int | 50 | Max records to return (1–200) |

### Response `200`

Array of treasury snapshot objects, each containing `current_tier`, `max_position_size`, `daily_loss_cap`, etc.

---

## GET `/analytics/performance`

Get aggregate performance statistics.

### Response `200`

```json
{
  "total_trades": 10,
  "win_rate": 0.6,
  "avg_pnl": 0.1234,
  "total_pnl": 1.234,
  "max_drawdown_pct": 0.05,
  "best_trade": 0.5,
  "worst_trade": -0.3,
  "avg_win": 0.3,
  "avg_loss": -0.15,
  "max_consecutive_wins": 4,
  "max_consecutive_losses": 2
}
```

---

## GET `/analytics/pnl-chart`

Get chronological cumulative PnL time series for charting.

### Response `200`

```json
[
  {
    "timestamp": "2026-04-07T12:00:00Z",
    "pnl": 0.49,
    "cumulative_pnl": 0.49
  }
]
```

---

## GET `/analytics/scenarios`

Get per-scenario performance breakdown.

### Response `200`

```json
[
  {
    "scenario": "bullish",
    "trades": 5,
    "win_rate": 0.6,
    "total_pnl": 0.82,
    "avg_pnl": 0.164
  }
]
```

---

## Error Responses

All endpoints may return:

| Status | Body | Meaning |
|--------|------|---------|
| `400` | `{ "detail": "..." }` | Invalid request (unknown scenario, bad params) |
| `404` | `{ "detail": "..." }` | Resource not found |
| `500` | `{ "detail": "..." }` | Internal server error |

---

## CORS

Allowed origins in development:
- `http://localhost:5173` (Vite dashboard)
- `http://localhost:3000`

All methods and headers are permitted.

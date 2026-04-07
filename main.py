from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router, get_trade_cycle
from config import get_settings
from execution.scheduler import CycleScheduler
from execution.watchdog import WatchdogService
from logging_config import setup_logging
from storage.database import init_db
from trust.identity import AgentIdentity
from trust.local_registry import LocalIdentityRegistry, generate_agent_id
from trust.wallet import get_wallet_address

_watchdog = WatchdogService(heartbeat_interval=30.0)
_scheduler = None
_registry = None


def _build_registry():
    settings = get_settings()
    if settings.identity_mode == "chain":
        from trust.chain_registry import ChainIdentityRegistry

        return ChainIdentityRegistry()
    return LocalIdentityRegistry()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _registry, _scheduler
    setup_logging()
    await init_db()

    _registry = _build_registry()

    # Auto-register agent identity
    wallet_addr = get_wallet_address()
    agent_id = generate_agent_id(wallet_addr)
    identity = AgentIdentity(
        agent_id=agent_id,
        name="TradeTribunal v1",
        description="Trust-gated autonomous trading agent",
        capabilities=["research", "tribunal", "execution", "signing"],
        wallet_address=wallet_addr,
        status="active",
    )
    await _registry.register(identity)

    # Start watchdog
    _watchdog.start()

    # Inject watchdog into trade cycle
    cycle = get_trade_cycle()
    cycle.watchdog = _watchdog

    # Start scheduler (only runs if scheduler_enabled and not manual_mode)
    _scheduler = CycleScheduler(cycle)
    _scheduler.start()

    yield

    if _scheduler:
        _scheduler.stop()
    _watchdog.stop()


app = FastAPI(
    title="Trade Tribunal",
    description="Trust-gated autonomous trading agent API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

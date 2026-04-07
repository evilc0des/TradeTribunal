from __future__ import annotations

from enum import StrEnum

from logging_config import get_logger

log = get_logger("lifecycle")


class CycleState(StrEnum):
    IDLE = "idle"
    RESEARCHING = "researching"
    CONFIRMING = "confirming"
    TRIBUNAL = "tribunal"
    EXECUTING = "executing"
    VALIDATING = "validating"
    UPDATING = "updating"


# Valid transitions: current_state -> set of allowed next states
TRANSITIONS: dict[CycleState, set[CycleState]] = {
    CycleState.IDLE: {CycleState.RESEARCHING},
    CycleState.RESEARCHING: {CycleState.CONFIRMING, CycleState.IDLE},
    CycleState.CONFIRMING: {CycleState.TRIBUNAL, CycleState.IDLE},
    CycleState.TRIBUNAL: {CycleState.EXECUTING, CycleState.IDLE},
    CycleState.EXECUTING: {CycleState.VALIDATING, CycleState.IDLE},
    CycleState.VALIDATING: {CycleState.UPDATING, CycleState.IDLE},
    CycleState.UPDATING: {CycleState.IDLE},
}


class LifecycleStateMachine:
    """Tracks the current state of a trade cycle."""

    def __init__(self) -> None:
        self.state = CycleState.IDLE
        self._history: list[tuple[CycleState, CycleState]] = []

    def transition(self, target: CycleState) -> None:
        allowed = TRANSITIONS.get(self.state, set())
        if target not in allowed:
            raise InvalidTransitionError(
                f"Cannot transition from {self.state} to {target}. "
                f"Allowed: {sorted(allowed)}"
            )
        old = self.state
        self.state = target
        self._history.append((old, target))
        log.info("state_transition", old=old, new=target)

    def reset(self) -> None:
        if self.state != CycleState.IDLE:
            self._history.append((self.state, CycleState.IDLE))
            self.state = CycleState.IDLE

    @property
    def history(self) -> list[tuple[CycleState, CycleState]]:
        return list(self._history)


class InvalidTransitionError(Exception):
    pass

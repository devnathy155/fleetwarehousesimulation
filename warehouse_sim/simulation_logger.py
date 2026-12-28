"""Deterministic tick-stamped JSON-lines simulation logging."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any


@dataclass(frozen=True, slots=True)
class SimulationEvent:
    """One stable event in the execution trace."""

    tick: int
    name: str
    details: tuple[tuple[str, Any], ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "tick": self.tick,
            "event": self.name,
            "details": {key: value for key, value in self.details},
        }


class SimulationLogger:
    """Own an ordered event collection and write deterministic UTF-8 output."""

    __slots__ = ("_events", "_sequence")

    def __init__(self) -> None:
        self._events: list[SimulationEvent] = []
        self._sequence = 0

    @property
    def events(self) -> tuple[SimulationEvent, ...]:
        return tuple(self._events)

    def record(self, tick: int, name: str, **details: Any) -> SimulationEvent:
        if isinstance(tick, bool) or not isinstance(tick, int):
            raise TypeError("tick must be an integer")
        if tick < 0:
            raise ValueError("tick must be a non-negative integer")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("event name must be a non-empty string")
        normalised = {key: self._normalise(value) for key, value in details.items()}
        event = SimulationEvent(tick, name.strip(), tuple(sorted(normalised.items())))
        self._events.append(event)
        self._sequence += 1
        return event

    def lines(self) -> tuple[str, ...]:
        return tuple(self._encode(event) for event in self._events)

    def to_bytes(self) -> bytes:
        if not self._events:
            return b""
        return ("\n".join(self.lines()) + "\n").encode("utf-8")

    def write(self, path: str | Path) -> None:
        if not isinstance(path, (str, Path)):
            raise TypeError("path must be a string or pathlib.Path")
        output = Path(path)
        output.write_bytes(self.to_bytes())

    @staticmethod
    def _encode(event: SimulationEvent) -> str:
        return json.dumps(
            event.as_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )

    @classmethod
    def _normalise(cls, value: Any) -> Any:
        if isinstance(value, MappingProxyType):
            value = dict(value)
        if isinstance(value, dict):
            return {str(key): cls._normalise(item) for key, item in sorted(value.items(), key=lambda item: str(item[0]))}
        if isinstance(value, (list, tuple)):
            return [cls._normalise(item) for item in value]
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        raise TypeError(f"event detail is not JSON serialisable: {type(value).__name__}")

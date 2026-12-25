from __future__ import annotations

from abc import ABC, abstractmethod

from models.circuit import CircuitSpec, ExecutionResult


class QuantumBackend(ABC):
    """Abstract base class for swappable quantum simulation backends."""

    name: str = "base"

    @abstractmethod
    def run(self, circuit: CircuitSpec) -> ExecutionResult:
        """Execute a canonical CircuitSpec and return normalized simulation outputs."""
        raise NotImplementedError
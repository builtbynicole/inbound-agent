"""Shared integration primitives."""

from __future__ import annotations

from dataclasses import dataclass


class IntegrationError(RuntimeError):
    """Raised when an integration wrapper cannot complete an operation."""


@dataclass
class OperationResult:
    service: str
    operation: str
    mode: str
    success: bool
    message: str
    payload: dict | list | None = None


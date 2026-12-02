"""Deterministic, claim-level checks against a short reference document."""

from .checker import Verdict, check_answer

__all__ = ["Verdict", "check_answer"]

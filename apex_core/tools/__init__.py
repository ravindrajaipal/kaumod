"""Public tool registry for KAUMOD.

Importing system_tools performs the legacy tool registration side effects.
"""
from .base import REGISTRY
from . import system_tools as _system_tools

__all__ = ["REGISTRY"]

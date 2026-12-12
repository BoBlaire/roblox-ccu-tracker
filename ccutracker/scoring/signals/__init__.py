"""Signal plugins. Every module here that defines SIGNAL is loaded automatically."""

from __future__ import annotations

import importlib
import logging
import pkgutil

log = logging.getLogger("scoring")


def load_signals() -> list:
    signals = []
    for mod in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if mod.name.startswith("_"):
            continue
        try:
            module = importlib.import_module(f"{__name__}.{mod.name}")
        except Exception:
            log.exception("could not load signal module %s", mod.name)
            continue
        sig = getattr(module, "SIGNAL", None)
        if sig is not None:
            signals.append(sig)
    return signals

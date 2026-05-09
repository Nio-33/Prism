"""Check registry.

Each check module calls `register(SomeCheck())` at module load time. Workers
and the API call `discover()` at startup to force-import every check module
so registrations happen.
"""

import importlib
import pkgutil

from app.checks.base import BaseCheck

_registry: dict[str, BaseCheck] = {}


def register(check: BaseCheck) -> BaseCheck:
    if check.id in _registry:
        raise ValueError(f"check {check.id!r} already registered")
    if not check.id:
        raise ValueError("check is missing an id")
    _registry[check.id] = check
    return check


def all_checks() -> list[BaseCheck]:
    return list(_registry.values())


def get_check(check_id: str) -> BaseCheck | None:
    return _registry.get(check_id)


def discover() -> None:
    """Walk every submodule of app.checks and import it.

    Side effect: each module's top-level `register(...)` call runs, which
    populates `_registry`. Idempotent — duplicate registration raises, so we
    swallow that case for safety on multi-call.
    """
    import app.checks as checks_pkg

    for module_info in pkgutil.walk_packages(checks_pkg.__path__, prefix="app.checks."):
        # Skip base/registry/runner — they don't define checks.
        if module_info.name in {
            "app.checks.base",
            "app.checks.registry",
            "app.checks.runner",
        }:
            continue
        try:
            importlib.import_module(module_info.name)
        except ValueError as e:
            if "already registered" not in str(e):
                raise

"""Machine-local gate results for the iPhone SE 2020 Linux project.

The file lives in state/results.json and is gitignored. It records observations
from the physical phone; it is never a substitute for a test.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from typing import Dict, Mapping

try:
    from .gates import (
        GateError,
        PHONE_GATE_ORDER,
        can_record,
        install_ready,
    )
except ImportError:  # when launcher/ is on sys.path as a directory
    from gates import (
        GateError,
        PHONE_GATE_ORDER,
        can_record,
        install_ready,
    )



DEFAULT_ROOT = Path(__file__).resolve().parent.parent


class StateError(RuntimeError):
    pass


def state_path(root: Path | str | None = None) -> Path:
    if root is None:
        root = Path(os.environ.get("SE2020_ROOT", DEFAULT_ROOT))
    else:
        root = Path(root)
    return root / "state" / "results.json"


def load(root: Path | str | None = None) -> Dict[str, dict]:
    path = state_path(root)
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise StateError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise StateError(f"{path} does not contain a JSON object")
    gates = data.get("gates", {})
    if not isinstance(gates, dict):
        raise StateError(f"{path} has an invalid gates object")
    return {name: value for name, value in gates.items() if isinstance(value, dict)}


def save(gates: Mapping[str, Mapping[str, object]], root: Path | str | None = None) -> Path:
    path = state_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": 1,
        "device": "iPhone12,8 (D79, A13/T8030)",
        "gates": dict(gates),
    }
    fd, temp = tempfile.mkstemp(prefix="results-", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(temp, path)
    except OSError as exc:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise StateError(f"cannot write {path}: {exc}") from exc
    return path


def record(
    gate: str,
    status: str,
    note: str = "",
    root: Path | str | None = None,
) -> bool:
    """Record a physical result. Return True when saved, False if gate blocked."""
    current = load(root)
    ok, reason = can_record(current, gate, status)
    if not ok:
        raise GateError(reason)
    current[gate] = {
        "status": status,
        "note": note,
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "requires_phone": True,
    }
    save(current, root)
    return True


def clear(root: Path | str | None = None) -> None:
    path = state_path(root)
    if path.exists():
        path.unlink()


def require_install(root: Path | str | None = None) -> tuple[bool, str]:
    gates = load(root)
    return install_ready(gates), "ok" if install_ready(gates) else "install gates are not complete"


def summarize(gates: Mapping[str, Mapping[str, object]] | None = None, root: Path | str | None = None) -> str:
    try:
        from .gates import gate_label, install_blockers
    except ImportError:
        from gates import gate_label, install_blockers

    if gates is None:
        gates = load(root)
    lines = ["Physical iPhone SE 2020 gates:"]
    for name in PHONE_GATE_ORDER:
        lines.append(f"  {name:16} {gate_label(gates, name)}")
    blockers = install_blockers(gates)
    lines.append("")
    if blockers:
        lines.append("Internal install is GATED: " + ", ".join(blockers))
    else:
        lines.append("Internal install gate is open; it still erases iOS.")
    return "\n".join(lines)

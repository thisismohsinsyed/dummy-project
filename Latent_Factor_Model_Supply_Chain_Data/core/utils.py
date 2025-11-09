from __future__ import annotations

import hashlib
import time
from contextlib import contextmanager


def canonical_hs(value) -> str | None:
    if value is None:
        return None
    s = str(value).strip()
    if s == "" or s.lower() == "nan":
        return None
    # strip decimals like 1234.0
    if "." in s:
        s = s.split(".")[0]
    # keep only digits
    s = "".join(ch for ch in s if ch.isdigit())
    return s or None


@contextmanager
def timer(name: str):
    t0 = time.time()
    yield
    dt = time.time() - t0
    print(f"[TIMER] {name}: {dt:.3f}s")


def dict_hash(d: dict) -> str:
    return hashlib.sha256(str(sorted(d.items())).encode()).hexdigest()[:12]


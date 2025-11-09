import json
import os
from dataclasses import dataclass, asdict, replace
from typing import Dict, Any
from pathlib import Path

# Use module location as base instead of cwd
_MODULE_DIR = Path(__file__).parent.parent
ARTIFACTS_DIR = str(_MODULE_DIR / "artifacts")
META_PATH = os.path.join(ARTIFACTS_DIR, "meta.json")


@dataclass
class AppConfig:
    beta: float = 0.3
    d: int = 20
    k_sim: int = 50
    prune_A: float = 1e-6
    sparsify_S: bool = True
    scale_C_rows: bool = True
    topK_A_per_row: int = 200
    api_token: str = os.environ.get("API_TOKEN", "")

    data_dir: str = str(_MODULE_DIR / "supply_chain_data")
    artifacts_dir: str = ARTIFACTS_DIR
    artifacts_history_dir: str = str(_MODULE_DIR / "artifacts_history")
    keep_last_builds: int = 5

    def to_public_dict(self) -> Dict[str, Any]:
        d = asdict(self).copy()
        d.pop("api_token", None)
        return d

    def update_from_dict(self, new: Dict[str, Any]) -> "AppConfig":
        # Allow updating all tunables plus data/artifacts dirs; keep api_token immutable here
        allowed = set(asdict(self).keys()) - {"api_token"}
        updates = {k: v for k, v in new.items() if k in allowed}
        return replace(self, **updates)

    def check_admin_auth(self, authorization_header: str | None) -> bool:
        if not self.api_token:
            return True  # if no token configured, allow (dev mode)
        if not authorization_header:
            return False
        token = authorization_header.replace("Bearer ", "").strip()
        return token == self.api_token

    def read_meta(self) -> Dict[str, Any]:
        try:
            with open(META_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return {}


_CONFIG = AppConfig()


def get_config() -> AppConfig:
    return _CONFIG


def set_config(cfg: AppConfig) -> None:
    global _CONFIG
    _CONFIG = cfg

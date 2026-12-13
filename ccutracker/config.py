"""Settings: built-in defaults, overridden by config.toml in the project root."""

from __future__ import annotations

import copy
import tomllib
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULTS: dict = {
    "general": {"data_dir": "data", "user_agent": "ccu-tracker/0.1"},
    "poller": {
        "interval_minutes": 15,
        "batch_size": 50,
        "requests_per_minute": 20,
        "quiet_ccu": 20, "poll_budget": 14000, "empty_every_n_cycles": 16, "quiet_every_n_cycles": 4, "votes_every_n_cycles": 4,
        "votes_requests_per_minute": 20,
        "metadata_refresh_hours": 24,
        "icons_requests_per_minute": 20,
    },
    "crawler": {
        "explore_requests_per_minute": 30,
        "search_requests_per_minute": 20,
        "search_pages_per_keyword": 5,
        "keyword_refresh_hours": 12,
        "max_name_keywords": 3000,
        "devices": ["computer", "high_end_phone", "low_end_phone", "high_end_tablet",
                    "low_end_tablet", "console", "vr", "all"],
        "seed_keywords": ["simulator", "obby", "tycoon"],
    },
    "sampler": {"interval_minutes": 60, "top_n": 30, "pages_per_game": 1, "requests_per_minute": 2},
    "scoring": {
        "interval_minutes": 60,
        "min_ccu": 50,
        "evidence_half_life_days": 365,
        "max_bot_fraction": 0.6,
        "background_bot_low": 0.0,
        "background_bot_high": 0.03,
        "refit_min_new_labels": 3,
        "refit_every_days": 7,
        "prior_strength": 4.0,
    },
    "estimate": {"head_window": [20, 200], "active_games": [20000, 36000, 60000], "break_slope_margin": 0.5},
    "retention": {"raw_days": 30, "hourly_days": 365},
    # RoWatcher's public daily history (see history.py). 500 requests/day/IP is theirs.
    "history": {"enabled": True, "max_games": 2000, "days": 730, "requests_per_day": 450, "refresh_days": 14},
    # Rolimons' game pages, used with their permission (see rolimons.py): once each, slowly.
    "rolimons": {"enabled": True, "max_games": 500, "days": 183, "gap_seconds": 45},
    "alerts": {"game_jump_factor": 10, "game_jump_min_ccu": 500, "platform_drop_pct": 20},
    "storage": {"db_warn_mb": 2048, "backups_keep": 10, "disk_warn_gb": 20},
    "gui": {"host": "127.0.0.1", "port": 8787, "theme": "dark", "open_in": "edge-app", "allowed_hosts": []},
}


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


@dataclass
class Config:
    raw: dict
    root: Path

    def section(self, name: str) -> dict:
        return self.raw.get(name, {})

    def get(self, section: str, key: str):
        return self.raw[section][key]

    @property
    def data_dir(self) -> Path:
        p = Path(self.raw["general"]["data_dir"])
        return p if p.is_absolute() else self.root / p

    @property
    def db_path(self) -> Path:
        return self.data_dir / "tracker.db"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def log_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def export_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def stop_file(self) -> Path:
        return self.data_dir / "stop.request"

    @property
    def pid_file(self) -> Path:
        return self.data_dir / "tracker.pid"

    def ensure_dirs(self) -> None:
        for d in (self.data_dir, self.backup_dir, self.log_dir, self.export_dir):
            d.mkdir(parents=True, exist_ok=True)


def load_config(path: Path | None = None, root: Path | None = None) -> Config:
    root = root or PROJECT_ROOT
    path = path or root / "config.toml"
    override = {}
    if path.exists():
        with open(path, "rb") as fh:
            override = tomllib.load(fh)
    return Config(raw=_merge(DEFAULTS, override), root=root)

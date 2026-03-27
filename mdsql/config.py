from __future__ import annotations

import os
from dataclasses import dataclass, field

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

CONFIG_PATH = os.path.expanduser("~/.mdsql")

# Keys that are handled directly by Config, not passed as connect_args.
_RESERVED_KEYS = {"url", "connect_args"}


@dataclass(frozen=True)
class Config:
    database_url: str
    connect_args: dict = field(default_factory=dict)


def load_config(database_url: str | None = None) -> Config:
    """Resolve a database URL from a raw URL, a named connection, or the default.

    Resolution order:
    1. If database_url contains '://' → use as-is (raw SQLAlchemy URL).
    2. If database_url is a name (no '://') → look up in ~/.mdsql connections.
    3. If database_url is None → use the 'default' key from ~/.mdsql.
    """
    if database_url and "://" in database_url:
        return Config(database_url=database_url)

    if not os.path.isfile(CONFIG_PATH):
        raise ValueError(
            f"Config file not found: {CONFIG_PATH}\n"
            "Create ~/.mdsql with a [connections.<name>] section, "
            "or pass a raw SQLAlchemy URL via --db."
        )

    with open(CONFIG_PATH, "rb") as f:
        data = tomllib.load(f)

    connections = data.get("connections", {})

    if database_url is None:
        name = data.get("default")
        if not name:
            raise ValueError(
                f"No 'default' key in {CONFIG_PATH} and no --db specified."
            )
    else:
        name = database_url

    if name not in connections:
        raise ValueError(
            f"Connection '{name}' not found in {CONFIG_PATH}. "
            f"Available: {', '.join(connections) or '(none)'}"
        )

    conn_data = connections[name]
    url = conn_data.get("url")
    if not url:
        raise ValueError(
            f"Connection '{name}' in {CONFIG_PATH} is missing a 'url' key."
        )

    # Explicit [connections.<name>.connect_args] table takes priority;
    # any other non-reserved keys are also forwarded as connect_args.
    connect_args = dict(conn_data.get("connect_args", {}))
    for k, v in conn_data.items():
        if k not in _RESERVED_KEYS and k not in connect_args:
            connect_args[k] = v

    return Config(database_url=url, connect_args=connect_args)

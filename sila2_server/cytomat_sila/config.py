"""Configuration loading without hardcoded hardware identifiers.

Resolution order for the serial port:
    1) environment variable ``CYTOMAT_COM_PORT``
    2) ``comport`` in the SiLA server config yaml
    3) ``COM_port`` in ``%ProgramData%\\Cytomat\\config.json`` (written by the
       open-cytomat-plus ``post_install`` setup)

No COM port, serial number or host name is ever embedded in code, feature XML
or test fixtures.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONFIG_DIR = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "Cytomat"


@dataclass
class DeviceConfig:
    port: str
    baudrate: int = 9600
    timeout_s: float = 2.0
    settle_s: float = 3.0
    busy_timeout_s: float = 150.0
    retries: int = 3
    storage_slots: list[int] = field(default_factory=lambda: list(range(2, 12)))
    camera_slot: int = 1


def resolve_com_port(explicit: str | None = None, config_dir: Path = DEFAULT_CONFIG_DIR) -> str:
    env_port = os.environ.get("CYTOMAT_COM_PORT")
    if env_port:
        return env_port
    if explicit and explicit != "<COM_PORT>":
        return explicit
    cfg_file = config_dir / "config.json"
    if cfg_file.exists():
        data = json.loads(cfg_file.read_text())
        port = data.get("COM_port")
        if port:
            return port
    raise RuntimeError(
        "No serial port configured. Set CYTOMAT_COM_PORT, pass 'comport' in the "
        "server config, or create %ProgramData%\\Cytomat\\config.json "
        "('COM_port') via open-cytomat-plus post_install."
    )


def from_mapping(cfg: dict, config_dir: Path = DEFAULT_CONFIG_DIR) -> DeviceConfig:
    """Build a DeviceConfig from the parsed yaml (config.example.yaml)."""
    return DeviceConfig(
        port=resolve_com_port(cfg.get("comport"), config_dir),
        baudrate=int(cfg.get("baudrate", 9600)),
        timeout_s=float(cfg.get("timeout_s", 2.0)),
        settle_s=float(cfg.get("settle_s", 3.0)),
        busy_timeout_s=float(cfg.get("busy_timeout_s", 150.0)),
        retries=int(cfg.get("retries", 3)),
        storage_slots=[int(s) for s in cfg.get("storage_slots", list(range(2, 12)))],
        camera_slot=int(cfg.get("camera_slot", 1)),
    )

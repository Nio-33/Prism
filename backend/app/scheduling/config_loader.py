"""Loader for prism.config.yaml — self-host configuration.

Schema (loose):
  monitored_domains:
    - domain: example.com
      schedule: "0 */6 * * *"   # cron expression
      alerts:
        - type: slack
          webhook_url_env: SLACK_WEBHOOK_URL
          on: [score_drop, cert_expiry]

  alerts:
    cert_expiry_days: [30, 14, 7, 1]
    score_drop_threshold: 5

  rate_limits:
    per_ip_per_hour: 0
    per_domain_seconds: 0

The file is optional. If absent, the scheduler is a no-op and the only effect
is that no scheduled scans run — manual/webhook scans still work.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(os.environ.get("PRISM_CONFIG_PATH", "/app/prism.config.yaml"))


@dataclass
class AlertDestination:
    type: str  # slack | discord | email | webhook
    on: list[str] = field(default_factory=list)
    webhook_url: str | None = None
    webhook_url_env: str | None = None
    to: str | None = None  # for email type

    def resolve_webhook_url(self) -> str | None:
        if self.webhook_url:
            return self.webhook_url
        if self.webhook_url_env:
            return os.environ.get(self.webhook_url_env)
        return None


@dataclass
class MonitoredDomain:
    domain: str
    schedule: str
    alerts: list[AlertDestination] = field(default_factory=list)


@dataclass
class GlobalAlerts:
    cert_expiry_days: list[int] = field(default_factory=lambda: [30, 14, 7, 1])
    score_drop_threshold: int = 5


@dataclass
class PrismConfig:
    monitored_domains: list[MonitoredDomain] = field(default_factory=list)
    alerts: GlobalAlerts = field(default_factory=GlobalAlerts)


def load_config(path: Path | None = None) -> PrismConfig:
    p = path or DEFAULT_CONFIG_PATH
    if not p.is_file():
        return PrismConfig()

    raw: dict[str, Any] = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return PrismConfig(
        monitored_domains=[_parse_domain(d) for d in raw.get("monitored_domains", [])],
        alerts=_parse_alerts(raw.get("alerts", {})),
    )


def _parse_domain(d: dict[str, Any]) -> MonitoredDomain:
    return MonitoredDomain(
        domain=d["domain"],
        schedule=d.get("schedule", "0 */24 * * *"),
        alerts=[_parse_dest(a) for a in d.get("alerts", [])],
    )


def _parse_dest(a: dict[str, Any]) -> AlertDestination:
    return AlertDestination(
        type=a["type"],
        on=list(a.get("on", [])),
        webhook_url=a.get("webhook_url"),
        webhook_url_env=a.get("webhook_url_env"),
        to=a.get("to"),
    )


def _parse_alerts(a: dict[str, Any]) -> GlobalAlerts:
    return GlobalAlerts(
        cert_expiry_days=list(a.get("cert_expiry_days", [30, 14, 7, 1])),
        score_drop_threshold=int(a.get("score_drop_threshold", 5)),
    )

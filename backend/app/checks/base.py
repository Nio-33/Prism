"""Check engine contracts.

Every check is a subclass of `BaseCheck` and implements `run(target)`. The
runner executes checks in parallel, applies a per-check timeout, and converts
unexpected exceptions into `Status.ERROR` results so a single broken check
cannot fail an entire scan.

`ScanTarget.fetch_page()` does a single shared HTTP GET behind a lock, so the
8+ header checks running in parallel result in 1 request to the target site
rather than 8. Cert/TLS/DNS/ports checks don't use it.
"""

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from urllib.parse import urlparse

import httpx


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Status(str, Enum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"
    ERROR = "error"


class Category(str, Enum):
    SECURITY = "security"
    PERFORMANCE = "performance"
    INFRASTRUCTURE = "infrastructure"
    HYGIENE = "hygiene"


@dataclass
class PageFetch:
    """Result of a single HTTP GET against the scan target.

    Headers use lowercase keys for case-insensitive lookup. Set-Cookie is
    preserved as a list of raw header values because multi-cookie responses
    have multiple Set-Cookie lines that a flat dict would collapse.
    """

    status_code: int | None
    headers: dict[str, str]
    set_cookie_lines: list[str]
    body: str
    error: str | None = None

    def header(self, name: str) -> str | None:
        return self.headers.get(name.lower())


@dataclass
class ScanTarget:
    """Input every check receives.

    Provides parsed URL components and a single shared `fetch_page()` so
    parallel header-related checks share one HTTP request.
    """

    url: str
    _fetch_lock: asyncio.Lock = field(
        default_factory=asyncio.Lock, repr=False, compare=False
    )
    _page: PageFetch | None = field(default=None, repr=False, compare=False)

    @property
    def hostname(self) -> str:
        return urlparse(self.url).hostname or ""

    @property
    def scheme(self) -> str:
        return urlparse(self.url).scheme or "https"

    @property
    def port(self) -> int:
        parsed = urlparse(self.url)
        if parsed.port:
            return parsed.port
        return 443 if parsed.scheme == "https" else 80

    async def fetch_page(self) -> PageFetch:
        """Fetch the target URL once and cache. Concurrent callers share one fetch."""
        async with self._fetch_lock:
            if self._page is None:
                self._page = await _fetch_once(self.url)
        return self._page


@dataclass
class CheckResult:
    """Structured output of a check.

    `score` is 0-100. `status` is the qualitative judgement. `raw_data` is
    a JSON-serializable dict — checks must NOT put `datetime` or other
    non-JSON-native types in here. Convert to ISO strings first.
    """

    check_id: str
    status: Status
    score: int
    severity: Severity
    observed_value: str | None = None
    expected_value: str | None = None
    raw_data: dict[str, Any] = field(default_factory=dict)
    remediation_id: str | None = None


class BaseCheck(ABC):
    """Subclass and implement `run`. Class attributes are the check's metadata.

    `dispatch_queue` controls execution mode:
      - None (default): the scan worker awaits `run()` inline via asyncio.gather.
      - str: the check is dispatched to that RQ queue. The queue's worker
        handler is responsible for persisting the CheckResult + publishing the
        SSE event itself; the scan worker polls Postgres for completion before
        aggregating. Used for Lighthouse, which needs a Chromium-equipped
        container that the lightweight default worker does not have.
    """

    id: str = ""
    category: Category = Category.SECURITY
    name: str = ""
    description: str = ""
    severity_when_failed: Severity = Severity.MEDIUM
    weight: float = 1.0
    timeout_seconds: int = 10
    dispatch_queue: str | None = None

    @abstractmethod
    async def run(self, target: ScanTarget) -> CheckResult: ...


async def _fetch_once(url: str) -> PageFetch:
    try:
        async with httpx.AsyncClient(
            timeout=8.0,
            follow_redirects=False,
            verify=False,  # cert validity is its own check; here we just want headers
        ) as client:
            resp = await client.get(url)
    except httpx.HTTPError as e:
        return PageFetch(
            status_code=None,
            headers={},
            set_cookie_lines=[],
            body="",
            error=f"{type(e).__name__}: {e}",
        )

    return PageFetch(
        status_code=resp.status_code,
        headers={k.lower(): v for k, v in resp.headers.items()},
        set_cookie_lines=resp.headers.get_list("set-cookie"),
        body=resp.text,
    )

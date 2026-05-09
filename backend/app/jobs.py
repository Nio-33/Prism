"""RQ queue dispatch.

RQ is sync-by-design — it pickles a function reference and arguments, and a
worker process unpickles and calls them. Async work happens inside the job
function via `asyncio.run`.
"""

from redis import Redis as SyncRedis
from rq import Queue

from app.config import settings

DEFAULT_QUEUE = "default"
LIGHTHOUSE_QUEUE = "lighthouse"

_sync_redis = SyncRedis.from_url(settings.redis_url)

default_queue = Queue(DEFAULT_QUEUE, connection=_sync_redis)
lighthouse_queue = Queue(LIGHTHOUSE_QUEUE, connection=_sync_redis)


def enqueue_scan(scan_id: str) -> None:
    """Enqueue a scan parent job. The scan worker will fan out to checks."""
    default_queue.enqueue(
        "app.workers.scan_worker.execute_scan",
        scan_id,
        job_timeout=240,  # hard cap: 4 min per scan (longer than Lighthouse's 110s)
        result_ttl=300,
    )


def enqueue_lighthouse(scan_id: str, url: str) -> None:
    """Enqueue a Lighthouse subprocess job. Runs only on the lighthouse worker."""
    lighthouse_queue.enqueue(
        "app.workers.lighthouse_worker.execute_lighthouse",
        scan_id,
        url,
        job_timeout=180,
        result_ttl=300,
    )

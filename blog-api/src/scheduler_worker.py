"""Standalone scheduled-task worker.

Run with:
    python -m src.scheduler_worker
"""

from __future__ import annotations

import asyncio
import logging
import socket
import uuid

from redis.asyncio import Redis, from_url

from src.apps.scheduled_task import services
from src.core.config import settings
from src.core.database import AsyncSessionLocal

logger = logging.getLogger(__name__)


async def _open_redis() -> Redis:
    redis: Redis = from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )
    await redis.ping()
    return redis


async def run_worker() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    worker_id = f"scheduler:{socket.gethostname()}:{uuid.uuid4().hex[:12]}"
    redis = await _open_redis()
    logger.info("scheduled task worker started: %s", worker_id)
    try:
        while True:
            async with AsyncSessionLocal() as db:
                await services.ensure_enabled_tasks_have_next_run(db)
                due_tasks = await services.list_due_tasks(db)
                for task in due_tasks:
                    logger.info("running scheduled task %s (%s)", task.id, task.name)
                    run = await services.execute_task(
                        db,
                        task,
                        trigger_type="schedule",
                        redis=redis,
                        locked_by=worker_id,
                    )
                    logger.info(
                        "scheduled task %s finished with status %s",
                        task.id,
                        run.status,
                    )
            await asyncio.sleep(settings.SCHEDULED_TASK_POLL_SECONDS)
    finally:
        await redis.close()


def main() -> None:
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        logger.info("scheduled task worker stopped")


if __name__ == "__main__":
    main()

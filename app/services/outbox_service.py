import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.db.models import OutboxEvent
from app.db.session import SessionLocal
from claims_domain.notifier import send_notification

logger = logging.getLogger(__name__)


def process_outbox_batch(batch_size: int = 50) -> int:
    delivered = 0
    with SessionLocal() as db:
        for _ in range(batch_size):
            event = db.scalar(
                select(OutboxEvent)
                .where(OutboxEvent.delivered_at.is_(None))
                .order_by(OutboxEvent.created_at, OutboxEvent.event_id)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if event is None:
                db.rollback()
                break

            payload = event.payload
            try:
                asyncio.run(
                    send_notification(
                        payload["recipient"],
                        payload["message"],
                    )
                )
                event.attempts += 1
                event.delivered_at = datetime.now(timezone.utc)
                db.commit()
                delivered += 1
            except Exception:
                db.rollback()
                with SessionLocal() as retry_db:
                    retry_event = retry_db.get(OutboxEvent, event.event_id)
                    if retry_event is not None:
                        retry_event.attempts += 1
                        retry_db.commit()
                logger.exception(
                    "Outbox delivery failed for event %s",
                    event.event_id,
                )
                raise
    return delivered

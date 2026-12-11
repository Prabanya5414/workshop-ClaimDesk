import logging
import time

from app.services.outbox_service import process_outbox_batch

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    while True:
        try:
            delivered = process_outbox_batch()
        except Exception:
            logger.exception("Outbox batch failed; it will be retried")
            time.sleep(2)
            continue
        time.sleep(0.25 if delivered else 1)


if __name__ == "__main__":
    main()

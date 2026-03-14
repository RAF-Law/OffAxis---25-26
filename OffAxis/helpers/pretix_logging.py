import logging
from typing import Any, Dict, Optional

# A Centralized Pretix Structured Logging Helper

logger = logging.getLogger("offaxis.pretix")


def pretix_log(
    level: str,
    event: str,
    *,
    message: str = "",
    order_id: Optional[int] = None,
    order_code: Optional[str] = None,
    organizer: Optional[str] = None,
    pretix_event: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
    exc: Exception | None = None,
) -> None:
    # Structured logging for the Pretix lifecycle.
    payload: Dict[str, Any] = {
        "component": "pretix",
        "event": event,
        "order_id": order_id,
        "pretix_order_code": order_code,
        "organizer": organizer,
        "pretix_event": pretix_event,
    }

    if extra:
        payload.update(extra)

    log_fn = getattr(logger, level, logger.info)

    if exc:
        logger.exception(message or event, extra=payload)
    else:
        log_fn(message or event, extra=payload)

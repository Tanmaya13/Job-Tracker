import logging
import uuid

from jobtracker.constants import DEFAULT_EXCEPTION_MESSAGE

logger = logging.getLogger("JobTracker")


def report_error(exc):
    """Log the exception with its traceback and return text that is safe to show the caller.

    The caller gets only the generic message and a short reference found in the log line,
    never the exception text (it can name tables, paths or SQL).
    """
    reference = uuid.uuid4().hex[:8]
    logger.error("Unhandled error %s: %s: %s", reference, type(exc).__name__, exc, exc_info=exc)
    return f"{DEFAULT_EXCEPTION_MESSAGE}. Reference {reference}"

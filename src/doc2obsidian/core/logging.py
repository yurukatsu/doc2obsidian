import logging
import sys


def setup_logging(level: int | str = logging.INFO) -> None:
    """Configure the ``doc2obsidian`` logger hierarchy.

    Args:
        level: Logging level (name or int). Defaults to ``INFO``.
    """
    logger = logging.getLogger("doc2obsidian")

    if logger.handlers:
        return

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )

    logger.addHandler(handler)
    logger.setLevel(level)

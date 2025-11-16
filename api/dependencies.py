"""Dependency injection for FastAPI."""

import logging
from pathlib import Path
from typing import Optional
from fastapi import Depends

from src.services.nasdaq_service import NasdaqService


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


class ServiceContainer:
    """Container for service instances."""

    _nasdaq_service: Optional[NasdaqService] = None
    _scraping_in_progress: bool = False
    _last_scrape_task_id: Optional[str] = None

    @classmethod
    def get_nasdaq_service(cls) -> NasdaqService:
        """Get or create NasdaqService instance.

        Returns:
            NasdaqService singleton instance
        """
        if cls._nasdaq_service is None:
            data_dir = Path("E:/Trading-Bot-Code/scraping-nasdaq-100/data")
            data_dir.mkdir(parents=True, exist_ok=True)

            cls._nasdaq_service = NasdaqService(
                data_dir=data_dir,
                cache_duration_hours=24
            )
            logger.info("Created new NasdaqService instance")

        return cls._nasdaq_service

    @classmethod
    def set_scraping_status(cls, in_progress: bool, task_id: Optional[str] = None) -> None:
        """Set scraping status.

        Args:
            in_progress: Whether scraping is in progress
            task_id: Optional task ID
        """
        cls._scraping_in_progress = in_progress
        if task_id:
            cls._last_scrape_task_id = task_id

    @classmethod
    def is_scraping(cls) -> bool:
        """Check if scraping is in progress.

        Returns:
            True if scraping is in progress
        """
        return cls._scraping_in_progress

    @classmethod
    def get_last_task_id(cls) -> Optional[str]:
        """Get last scrape task ID.

        Returns:
            Last task ID or None
        """
        return cls._last_scrape_task_id

    @classmethod
    def reset(cls) -> None:
        """Reset all services (mainly for testing)."""
        cls._nasdaq_service = None
        cls._scraping_in_progress = False
        cls._last_scrape_task_id = None


def get_nasdaq_service() -> NasdaqService:
    """Dependency for getting NasdaqService.

    Returns:
        NasdaqService instance
    """
    return ServiceContainer.get_nasdaq_service()


def check_scraping_status() -> bool:
    """Dependency for checking scraping status.

    Returns:
        True if scraping is in progress
    """
    return ServiceContainer.is_scraping()


async def verify_data_directory() -> bool:
    """Verify data directory exists and is accessible.

    Returns:
        True if data directory is accessible
    """
    try:
        data_dir = Path("E:/Trading-Bot-Code/scraping-nasdaq-100/data")
        if not data_dir.exists():
            data_dir.mkdir(parents=True, exist_ok=True)

        # Check if we can write to the directory
        test_file = data_dir / ".test_write"
        test_file.touch()
        test_file.unlink()

        return True
    except Exception as e:
        logger.error(f"Data directory verification failed: {e}")
        return False


async def verify_symbols_file() -> bool:
    """Verify symbols file exists.

    Returns:
        True if symbols file exists
    """
    try:
        symbols_file = Path("E:/Trading-Bot-Code/scraping-nasdaq-100/data/clean_symbols.txt")
        return symbols_file.exists()
    except Exception as e:
        logger.error(f"Symbols file verification failed: {e}")
        return False


class RequestContext:
    """Context for request tracking."""

    def __init__(self, request_id: str):
        """Initialize request context.

        Args:
            request_id: Unique request identifier
        """
        self.request_id = request_id
        self.start_time = None

    def __enter__(self):
        """Enter context."""
        import time
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context."""
        if self.start_time:
            import time
            duration = time.time() - self.start_time
            logger.info(f"Request {self.request_id} completed in {duration:.3f}s")
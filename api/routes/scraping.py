"""Scraping endpoints for NASDAQ-100 API."""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from src.services.nasdaq_service import NasdaqService
from src.utils.exceptions import (
    NasdaqScraperException,
    FileOperationError,
    ValidationError
)

from ..models.schemas import (
    ScrapeRequest,
    ScrapeResponse,
    StatusResponse,
    ScrapeStatus
)
from ..dependencies import (
    get_nasdaq_service,
    check_scraping_status,
    ServiceContainer
)


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Scraping"])


async def background_scrape_task(
    nasdaq_service: NasdaqService,
    task_id: str,
    force_refresh: bool,
    use_cache: bool
) -> None:
    """Background task for scraping data.

    Args:
        nasdaq_service: NasdaqService instance
        task_id: Unique task identifier
        force_refresh: Whether to force refresh
        use_cache: Whether to use cache
    """
    logger.info(f"Starting background scrape task {task_id}")
    ServiceContainer.set_scraping_status(True, task_id)

    try:
        # Perform the scraping
        await nasdaq_service.scrape_and_save(
            use_cache=use_cache,
            force_refresh=force_refresh
        )
        logger.info(f"Background scrape task {task_id} completed successfully")

    except Exception as e:
        logger.error(f"Background scrape task {task_id} failed: {e}")

    finally:
        ServiceContainer.set_scraping_status(False)


@router.post("/scrape", response_model=ScrapeResponse)
async def trigger_scraping(
    request: ScrapeRequest,
    background_tasks: BackgroundTasks,
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service),
    is_scraping: bool = Depends(check_scraping_status)
) -> ScrapeResponse:
    """Trigger re-scraping process.

    This endpoint initiates a background scraping task to fetch fresh NASDAQ-100 data.
    If a scraping task is already in progress, it returns the current status.

    Args:
        request: Scraping request parameters
        background_tasks: FastAPI background tasks
        nasdaq_service: Injected NasdaqService
        is_scraping: Current scraping status

    Returns:
        ScrapeResponse with status and task information

    Raises:
        HTTPException: If scraping cannot be initiated
    """
    try:
        # Check if scraping is already in progress
        if is_scraping:
            last_task_id = ServiceContainer.get_last_task_id()
            return ScrapeResponse(
                status=ScrapeStatus.IN_PROGRESS,
                message="Scraping already in progress",
                task_id=last_task_id,
                data_available=True,
                last_scrape_date=nasdaq_service._cache_time
            )

        # Check if we need to scrape or can use cache
        if not request.force_refresh and request.use_cache:
            if nasdaq_service.is_cache_valid():
                return ScrapeResponse(
                    status=ScrapeStatus.COMPLETED,
                    message="Using cached data (still valid)",
                    task_id=None,
                    data_available=True,
                    last_scrape_date=nasdaq_service._cache_time
                )

        # Generate task ID
        task_id = f"task_{uuid.uuid4().hex[:8]}"

        # Start background scraping task
        background_tasks.add_task(
            background_scrape_task,
            nasdaq_service,
            task_id,
            request.force_refresh,
            request.use_cache
        )

        return ScrapeResponse(
            status=ScrapeStatus.IN_PROGRESS,
            message="Scraping task initiated",
            task_id=task_id,
            data_available=nasdaq_service._cached_data is not None,
            last_scrape_date=nasdaq_service._cache_time
        )

    except FileOperationError as e:
        logger.error(f"File operation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "FILE_OPERATION_ERROR",
                "message": str(e),
                "details": e.details
            }
        )

    except Exception as e:
        logger.error(f"Unexpected error triggering scrape: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_ERROR",
                "message": f"Failed to trigger scraping: {str(e)}"
            }
        )


@router.get("/status", response_model=StatusResponse)
async def get_scraping_status(
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service),
    is_scraping: bool = Depends(check_scraping_status)
) -> StatusResponse:
    """Check current scraping status.

    Returns information about the current scraping state, last scrape date,
    and cache validity.

    Args:
        nasdaq_service: Injected NasdaqService
        is_scraping: Current scraping status

    Returns:
        StatusResponse with detailed status information
    """
    try:
        # Determine scraping status
        if is_scraping:
            scraping_status = ScrapeStatus.IN_PROGRESS
        else:
            scraping_status = ScrapeStatus.IDLE

        # Get cached data info
        cached_data = nasdaq_service._cached_data
        total_companies = None
        last_scrape_date = None

        if cached_data:
            total_companies = cached_data.total_companies
            last_scrape_date = cached_data.scrape_date

        return StatusResponse(
            scraping_status=scraping_status,
            last_scrape_date=last_scrape_date,
            total_companies=total_companies,
            cache_valid=nasdaq_service.is_cache_valid(),
            cache_duration_hours=nasdaq_service.cache_duration_hours,
            data_available=cached_data is not None
        )

    except Exception as e:
        logger.error(f"Error getting status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_ERROR",
                "message": f"Failed to get status: {str(e)}"
            }
        )


@router.post("/refresh", response_model=ScrapeResponse)
async def force_refresh(
    background_tasks: BackgroundTasks,
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service),
    is_scraping: bool = Depends(check_scraping_status)
) -> ScrapeResponse:
    """Force refresh of NASDAQ data.

    This endpoint forces a refresh of the data, bypassing the cache.

    Args:
        background_tasks: FastAPI background tasks
        nasdaq_service: Injected NasdaqService
        is_scraping: Current scraping status

    Returns:
        ScrapeResponse with status and task information

    Raises:
        HTTPException: If refresh cannot be initiated
    """
    # This is equivalent to scrape with force_refresh=True
    request = ScrapeRequest(force_refresh=True, use_cache=False)
    return await trigger_scraping(
        request,
        background_tasks,
        nasdaq_service,
        is_scraping
    )
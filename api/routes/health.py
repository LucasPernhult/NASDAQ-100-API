"""Health check endpoints for NASDAQ-100 API."""

import logging
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, status

from ..models.schemas import HealthResponse, HealthStatus
from ..dependencies import (
    verify_data_directory,
    verify_symbols_file,
    get_nasdaq_service
)
from src.services.nasdaq_service import NasdaqService


logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK
)
async def health_check(
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service)
) -> HealthResponse:
    """Health check endpoint.

    Performs various health checks and returns the overall health status
    of the API service.

    Args:
        nasdaq_service: Injected NasdaqService

    Returns:
        HealthResponse with health status and individual check results
    """
    checks = {}
    overall_status = HealthStatus.HEALTHY

    # Check 1: File system access
    try:
        data_dir_ok = await verify_data_directory()
        checks["file_system"] = data_dir_ok
        if not data_dir_ok:
            overall_status = HealthStatus.DEGRADED
    except Exception as e:
        logger.error(f"File system check failed: {e}")
        checks["file_system"] = False
        overall_status = HealthStatus.UNHEALTHY

    # Check 2: Symbols file existence
    try:
        symbols_ok = await verify_symbols_file()
        checks["symbols_file"] = symbols_ok
        if not symbols_ok and overall_status == HealthStatus.HEALTHY:
            overall_status = HealthStatus.DEGRADED
    except Exception as e:
        logger.error(f"Symbols file check failed: {e}")
        checks["symbols_file"] = False
        if overall_status == HealthStatus.HEALTHY:
            overall_status = HealthStatus.DEGRADED

    # Check 3: NasdaqService availability
    try:
        service_ok = nasdaq_service is not None
        checks["scraper_service"] = service_ok
        if not service_ok:
            overall_status = HealthStatus.UNHEALTHY
    except Exception as e:
        logger.error(f"Service check failed: {e}")
        checks["scraper_service"] = False
        overall_status = HealthStatus.UNHEALTHY

    # Check 4: Data availability
    try:
        has_data = nasdaq_service._cached_data is not None or \
                   nasdaq_service.output_file.exists()
        checks["data_available"] = has_data
        # Data availability doesn't affect health, just informational
    except Exception as e:
        logger.error(f"Data availability check failed: {e}")
        checks["data_available"] = False

    # Check 5: Cache status
    try:
        cache_valid = nasdaq_service.is_cache_valid()
        checks["cache_valid"] = cache_valid
        # Cache validity doesn't affect health, just informational
    except Exception as e:
        logger.error(f"Cache check failed: {e}")
        checks["cache_valid"] = False

    return HealthResponse(
        status=overall_status,
        service="nasdaq-scraper-api",
        version="1.0.0",
        timestamp=datetime.now(),
        checks=checks
    )


@router.get(
    "/ready",
    response_model=dict,
    status_code=status.HTTP_200_OK
)
async def readiness_check(
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service)
) -> dict:
    """Readiness check endpoint.

    Checks if the service is ready to handle requests.

    Args:
        nasdaq_service: Injected NasdaqService

    Returns:
        Dict with readiness status
    """
    ready = True
    message = "Service is ready"

    # Check if essential components are available
    if not await verify_data_directory():
        ready = False
        message = "Data directory not accessible"
    elif not await verify_symbols_file():
        ready = False
        message = "Symbols file not found"
    elif nasdaq_service is None:
        ready = False
        message = "Service not initialized"

    return {
        "ready": ready,
        "message": message,
        "timestamp": datetime.now().isoformat()
    }


@router.get(
    "/liveness",
    response_model=dict,
    status_code=status.HTTP_200_OK
)
async def liveness_check() -> dict:
    """Liveness check endpoint.

    Simple endpoint to check if the service is alive and responding.

    Returns:
        Dict with liveness status
    """
    return {
        "alive": True,
        "timestamp": datetime.now().isoformat()
    }
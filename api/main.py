"""Main FastAPI application for NASDAQ-100 scraper API."""

import logging
import sys
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from api.routes import scraping, companies, health
from api.middleware.middleware import (
    RequestLoggingMiddleware,
    ErrorHandlingMiddleware,
    RateLimitMiddleware
)
from api.dependencies import ServiceContainer


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("api.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle.

    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("Starting NASDAQ-100 Scraper API...")

    # Initialize services
    nasdaq_service = ServiceContainer.get_nasdaq_service()
    logger.info(f"Initialized NasdaqService with data directory: {nasdaq_service.data_dir}")

    # Check for existing data
    if nasdaq_service.output_file.exists():
        logger.info("Found existing data file")
        try:
            # Try to load cached data
            cached_data = await nasdaq_service.get_cached_data()
            if cached_data:
                logger.info(f"Loaded cached data with {cached_data.total_companies} companies")
        except Exception as e:
            logger.warning(f"Failed to load cached data: {e}")
    else:
        logger.info("No existing data found. Please trigger a scrape to populate data.")

    yield

    # Shutdown
    logger.info("Shutting down NASDAQ-100 Scraper API...")
    ServiceContainer.reset()


# Create FastAPI application
app = FastAPI(
    title="NASDAQ-100 Scraper API",
    description="REST API for scraping and retrieving NASDAQ-100 company data",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# Add middleware

# CORS middleware - should be added first
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Response-Time", "X-RateLimit-*"]
)

# Custom middleware
app.add_middleware(RateLimitMiddleware, max_requests=100, window_seconds=60)
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(RequestLoggingMiddleware)


# Include routers
app.include_router(health.router)
app.include_router(scraping.router)
app.include_router(companies.router)


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information.

    Returns:
        Dict with API information and available endpoints
    """
    return {
        "service": "NASDAQ-100 Scraper API",
        "version": "1.0.0",
        "description": "REST API for scraping and retrieving NASDAQ-100 company data",
        "endpoints": {
            "health": {
                "GET /health": "Health check endpoint",
                "GET /ready": "Readiness check",
                "GET /liveness": "Liveness check"
            },
            "scraping": {
                "POST /api/v1/scrape": "Trigger re-scraping process",
                "GET /api/v1/status": "Check scraping status",
                "POST /api/v1/refresh": "Force refresh data"
            },
            "companies": {
                "GET /api/v1/companies": "Get all companies",
                "GET /api/v1/companies/{symbol}": "Get specific company",
                "GET /api/v1/companies/search/{query}": "Search companies",
                "GET /api/v1/statistics": "Get data statistics",
                "GET /api/v1/validate": "Validate symbols file"
            }
        },
        "documentation": {
            "swagger": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json"
        }
    }


# Custom error handlers

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Handle 404 errors.

    Args:
        request: HTTP request
        exc: Exception

    Returns:
        JSON response with error details
    """
    return JSONResponse(
        status_code=404,
        content={
            "error": "NOT_FOUND",
            "message": f"The requested resource '{request.url.path}' was not found",
            "request_id": getattr(request.state, "request_id", None)
        }
    )


@app.exception_handler(405)
async def method_not_allowed_handler(request: Request, exc):
    """Handle 405 errors.

    Args:
        request: HTTP request
        exc: Exception

    Returns:
        JSON response with error details
    """
    return JSONResponse(
        status_code=405,
        content={
            "error": "METHOD_NOT_ALLOWED",
            "message": f"Method '{request.method}' is not allowed for '{request.url.path}'",
            "request_id": getattr(request.state, "request_id", None)
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    """Handle 500 errors.

    Args:
        request: HTTP request
        exc: Exception

    Returns:
        JSON response with error details
    """
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An internal server error occurred",
            "request_id": getattr(request.state, "request_id", None)
        }
    )


if __name__ == "__main__":
    # This block is for development/testing only
    # Use the start_api.py script or uvicorn command for production
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=7654,
        log_level="info",
        reload=False
    )
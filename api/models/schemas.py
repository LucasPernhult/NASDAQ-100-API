"""Pydantic models for API request/response schemas."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class HealthStatus(str, Enum):
    """Health check status enum."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class ScrapeStatus(str, Enum):
    """Scraping status enum."""
    IDLE = "idle"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class CompanyResponse(BaseModel):
    """Response model for company data."""

    symbol: str = Field(..., description="Stock ticker symbol")
    name: str = Field(..., description="Company name")

    class Config:
        json_schema_extra = {
            "example": {
                "symbol": "AAPL",
                "name": "Apple Inc."
            }
        }


class NasdaqDataResponse(BaseModel):
    """Response model for complete NASDAQ data."""

    source: str = Field(..., description="Data source")
    scrape_date: datetime = Field(..., description="Date when data was scraped")
    total_companies: int = Field(..., description="Total number of companies")
    companies: List[CompanyResponse] = Field(..., description="List of companies")

    class Config:
        json_schema_extra = {
            "example": {
                "source": "clean_symbols.txt",
                "scrape_date": "2025-01-16T10:30:00",
                "total_companies": 102,
                "companies": [
                    {"symbol": "AAPL", "name": "Apple Inc."},
                    {"symbol": "MSFT", "name": "Microsoft Corporation"}
                ]
            }
        }


class ScrapeRequest(BaseModel):
    """Request model for triggering scrape."""

    force_refresh: bool = Field(
        default=False,
        description="Force refresh even if cache is valid"
    )
    use_cache: bool = Field(
        default=True,
        description="Whether to use cached data if available"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "force_refresh": False,
                "use_cache": True
            }
        }


class ScrapeResponse(BaseModel):
    """Response model for scrape operation."""

    status: ScrapeStatus = Field(..., description="Current scrape status")
    message: str = Field(..., description="Status message")
    task_id: Optional[str] = Field(None, description="Background task ID")
    data_available: bool = Field(..., description="Whether data is available")
    last_scrape_date: Optional[datetime] = Field(None, description="Last successful scrape date")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "in_progress",
                "message": "Scraping task initiated",
                "task_id": "task_abc123",
                "data_available": True,
                "last_scrape_date": "2025-01-16T10:30:00"
            }
        }


class StatusResponse(BaseModel):
    """Response model for API status."""

    scraping_status: ScrapeStatus = Field(..., description="Current scraping status")
    last_scrape_date: Optional[datetime] = Field(None, description="Last successful scrape")
    total_companies: Optional[int] = Field(None, description="Number of companies in database")
    cache_valid: bool = Field(..., description="Whether cache is valid")
    cache_duration_hours: int = Field(..., description="Cache duration in hours")
    data_available: bool = Field(..., description="Whether data is available")

    class Config:
        json_schema_extra = {
            "example": {
                "scraping_status": "idle",
                "last_scrape_date": "2025-01-16T10:30:00",
                "total_companies": 102,
                "cache_valid": True,
                "cache_duration_hours": 24,
                "data_available": True
            }
        }


class HealthResponse(BaseModel):
    """Response model for health check."""

    status: HealthStatus = Field(..., description="Health status")
    service: str = Field(default="nasdaq-scraper-api", description="Service name")
    version: str = Field(default="1.0.0", description="API version")
    timestamp: datetime = Field(default_factory=datetime.now, description="Current timestamp")
    checks: Dict[str, bool] = Field(..., description="Individual health checks")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "service": "nasdaq-scraper-api",
                "version": "1.0.0",
                "timestamp": "2025-01-16T10:30:00",
                "checks": {
                    "database": True,
                    "file_system": True,
                    "scraper": True
                }
            }
        }


class ErrorResponse(BaseModel):
    """Response model for errors."""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.now, description="Error timestamp")
    request_id: Optional[str] = Field(None, description="Request ID for tracking")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "RESOURCE_NOT_FOUND",
                "message": "Company with symbol XYZ not found",
                "details": {"symbol": "XYZ"},
                "timestamp": "2025-01-16T10:30:00",
                "request_id": "req_abc123"
            }
        }


class CompanySearchRequest(BaseModel):
    """Request model for company search."""

    query: str = Field(..., min_length=1, description="Search query")

    @validator("query")
    def validate_query(cls, v):
        """Validate search query."""
        if not v or not v.strip():
            raise ValueError("Search query cannot be empty")
        return v.strip()

    class Config:
        json_schema_extra = {
            "example": {
                "query": "Apple"
            }
        }


class CompanySortRequest(BaseModel):
    """Request model for sorted companies."""

    sort_by: str = Field(
        default="symbol",
        description="Field to sort by",
        pattern="^(symbol|name)$"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "sort_by": "symbol"
            }
        }


class StatisticsResponse(BaseModel):
    """Response model for statistics."""

    total_companies: int = Field(..., description="Total number of companies")
    source: str = Field(..., description="Data source")
    scrape_date: datetime = Field(..., description="Last scrape date")
    cache_valid: bool = Field(..., description="Whether cache is valid")
    companies_by_first_letter: Dict[str, int] = Field(..., description="Distribution by first letter")
    longest_company_name: Dict[str, Any] = Field(..., description="Company with longest name")
    shortest_company_name: Dict[str, Any] = Field(..., description="Company with shortest name")

    class Config:
        json_schema_extra = {
            "example": {
                "total_companies": 102,
                "source": "clean_symbols.txt",
                "scrape_date": "2025-01-16T10:30:00",
                "cache_valid": True,
                "companies_by_first_letter": {"A": 10, "M": 5},
                "longest_company_name": {
                    "name": "Advanced Micro Devices, Inc.",
                    "symbol": "AMD",
                    "length": 29
                },
                "shortest_company_name": {
                    "name": "EA Inc.",
                    "symbol": "EA",
                    "length": 7
                }
            }
        }


class ValidationResponse(BaseModel):
    """Response model for validation results."""

    file_path: str = Field(..., description="Path to validated file")
    total_symbols: int = Field(..., description="Total symbols in file")
    known_nasdaq_100: int = Field(..., description="Known NASDAQ-100 symbols")
    unknown_symbols: List[str] = Field(..., description="Unknown symbols")
    validation_passed: bool = Field(..., description="Whether validation passed")
    duplicate_check_passed: bool = Field(..., description="Whether duplicate check passed")

    class Config:
        json_schema_extra = {
            "example": {
                "file_path": "clean_symbols.txt",
                "total_symbols": 102,
                "known_nasdaq_100": 102,
                "unknown_symbols": [],
                "validation_passed": True,
                "duplicate_check_passed": True
            }
        }
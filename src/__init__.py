"""NASDAQ-100 Scraper - Modular Python package for scraping NASDAQ-100 data."""

from .models import Company, NasdaqData, NASDAQ_100_COMPANIES
from .core import NasdaqScraper
from .services import NasdaqService
from .validators import NasdaqValidator
from .utils import (
    NasdaqScraperException,
    ValidationError,
    DataFetchError,
    FileOperationError,
    ConfigurationError,
    ScrapingError,
)

__version__ = "1.0.0"
__author__ = "Trading Bot Development Team"

__all__ = [
    # Models
    "Company",
    "NasdaqData",
    "NASDAQ_100_COMPANIES",
    # Core
    "NasdaqScraper",
    # Services
    "NasdaqService",
    # Validators
    "NasdaqValidator",
    # Exceptions
    "NasdaqScraperException",
    "ValidationError",
    "DataFetchError",
    "FileOperationError",
    "ConfigurationError",
    "ScrapingError",
]
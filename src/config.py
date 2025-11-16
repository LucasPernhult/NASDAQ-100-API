"""
Configuration settings for the NASDAQ-100 scraper.

This module contains all configuration parameters, API endpoints,
and constants used throughout the scraping project.
"""

from pathlib import Path
from typing import Dict, List, Optional
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent.absolute()
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
OUTPUT_DIR = PROJECT_ROOT / "output"
CSV_OUTPUT_DIR = OUTPUT_DIR / "csv"
JSON_OUTPUT_DIR = OUTPUT_DIR / "json"

# Create directories if they don't exist
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, CSV_OUTPUT_DIR, JSON_OUTPUT_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Scraping configuration
class ScraperConfig:
    """Configuration for web scraping operations."""

    # Request headers
    HEADERS: Dict[str, str] = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1'
    }

    # Rate limiting
    REQUEST_DELAY: float = 1.0  # Seconds between requests
    MAX_RETRIES: int = 3
    RETRY_DELAY: float = 5.0  # Seconds between retries

    # Timeouts
    REQUEST_TIMEOUT: int = 30  # Seconds

    # Batch processing
    BATCH_SIZE: int = 10

    # Selenium configuration (if needed)
    SELENIUM_HEADLESS: bool = True
    SELENIUM_WAIT_TIMEOUT: int = 10  # Seconds

# NASDAQ-100 specific configuration
class NasdaqConfig:
    """Configuration specific to NASDAQ-100 data."""

    # List of NASDAQ-100 tickers (sample - expand as needed)
    TICKERS: List[str] = [
        'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'GOOG', 'META', 'TSLA', 'NVDA',
        'AVGO', 'ASML', 'COST', 'NFLX', 'AZN', 'PEP', 'TMUS', 'CSCO',
        'ADBE', 'AMD', 'INTC', 'CMCSA', 'TXN', 'QCOM', 'HON', 'AMGN',
        # Add more tickers as needed
    ]

    # Data fields to scrape
    FIELDS_TO_SCRAPE: List[str] = [
        'ticker', 'company_name', 'current_price', 'price_change',
        'price_change_pct', 'volume', 'market_cap', 'pe_ratio',
        'dividend_yield', '52_week_high', '52_week_low', 'timestamp'
    ]

    # URLs and endpoints
    BASE_URL: str = "https://finance.yahoo.com"
    QUOTE_URL_TEMPLATE: str = f"{BASE_URL}/quote/{{ticker}}"

    # Alternative data sources
    ALTERNATIVE_SOURCES: Dict[str, str] = {
        'yahoo_finance': 'https://finance.yahoo.com',
        'nasdaq': 'https://www.nasdaq.com',
        'marketwatch': 'https://www.marketwatch.com',
    }

# Logging configuration
class LogConfig:
    """Configuration for logging."""

    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE: Optional[str] = os.getenv('LOG_FILE', None)
    LOG_FORMAT: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    LOG_DATE_FORMAT: str = '%Y-%m-%d %H:%M:%S'

# Export configuration
class ExportConfig:
    """Configuration for data export."""

    CSV_ENCODING: str = 'utf-8'
    CSV_DELIMITER: str = ','
    JSON_INDENT: int = 2
    TIMESTAMP_FORMAT: str = '%Y-%m-%d %H:%M:%S'

    # File naming
    FILE_NAME_PREFIX: str = 'nasdaq100_data'
    INCLUDE_TIMESTAMP_IN_FILENAME: bool = True

# API configuration (if using any APIs)
class APIConfig:
    """Configuration for API access."""

    API_KEY: Optional[str] = os.getenv('API_KEY')
    API_SECRET: Optional[str] = os.getenv('API_SECRET')
    API_BASE_URL: Optional[str] = os.getenv('API_BASE_URL')

# Validation settings
class ValidationConfig:
    """Configuration for data validation."""

    MIN_PRICE: float = 0.01
    MAX_PRICE: float = 1000000.0
    REQUIRED_FIELDS: List[str] = ['ticker', 'current_price', 'timestamp']

# Create a master config object
class Config:
    """Master configuration object."""

    scraper = ScraperConfig()
    nasdaq = NasdaqConfig()
    logging = LogConfig()
    export = ExportConfig()
    api = APIConfig()
    validation = ValidationConfig()

    @classmethod
    def get_all_settings(cls) -> Dict[str, any]:
        """Return all configuration settings as a dictionary."""
        return {
            'project_root': str(PROJECT_ROOT),
            'data_directories': {
                'raw': str(RAW_DATA_DIR),
                'processed': str(PROCESSED_DATA_DIR),
                'output': str(OUTPUT_DIR)
            },
            'scraper_settings': {
                'request_delay': cls.scraper.REQUEST_DELAY,
                'max_retries': cls.scraper.MAX_RETRIES,
                'timeout': cls.scraper.REQUEST_TIMEOUT
            },
            'nasdaq_settings': {
                'ticker_count': len(cls.nasdaq.TICKERS),
                'fields_count': len(cls.nasdaq.FIELDS_TO_SCRAPE)
            }
        }

# Export the main configuration object
config = Config()
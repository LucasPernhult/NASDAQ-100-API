"""Core scraping logic for NASDAQ-100 data."""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
import aiofiles
from aiohttp import ClientSession, ClientTimeout, ClientError

from ..models import Company, NasdaqData, NASDAQ_100_COMPANIES
from ..validators import NasdaqValidator
from ..utils.exceptions import (
    DataFetchError,
    FileOperationError,
    ValidationError,
    ScrapingError
)

logger = logging.getLogger(__name__)


class NasdaqScraper:
    """Async scraper for NASDAQ-100 data."""

    DEFAULT_SOURCE = "https://www.cnbc.com/nasdaq-100/"
    DEFAULT_TIMEOUT = ClientTimeout(total=30)
    DEFAULT_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    def __init__(
        self,
        source_url: Optional[str] = None,
        timeout: Optional[ClientTimeout] = None,
        user_agent: Optional[str] = None
    ) -> None:
        """Initialize NASDAQ scraper.

        Args:
            source_url: Source URL for NASDAQ data
            timeout: HTTP client timeout
            user_agent: User agent string for requests
        """
        self.source_url = source_url or self.DEFAULT_SOURCE
        self.timeout = timeout or self.DEFAULT_TIMEOUT
        self.user_agent = user_agent or self.DEFAULT_USER_AGENT
        self.validator = NasdaqValidator()

    async def read_symbols_from_file(self, file_path: Path) -> List[str]:
        """Read symbols from a text file asynchronously.

        Args:
            file_path: Path to the symbols file

        Returns:
            List of stock symbols

        Raises:
            FileOperationError: If file cannot be read
            ValidationError: If symbols are invalid
        """
        try:
            logger.info(f"Reading symbols from {file_path}")

            if not file_path.exists():
                raise FileOperationError(
                    "read",
                    str(file_path),
                    "File does not exist"
                )

            async with aiofiles.open(file_path, "r") as f:
                content = await f.read()

            # Parse symbols from file
            symbols = [
                line.strip()
                for line in content.splitlines()
                if line.strip()
            ]

            # Validate symbols
            validated_symbols = self.validator.validate_symbol_list(symbols)

            logger.info(f"Successfully read {len(validated_symbols)} symbols")
            return validated_symbols

        except (IOError, OSError) as e:
            logger.error(f"Failed to read file {file_path}: {e}")
            raise FileOperationError(
                "read",
                str(file_path),
                str(e)
            )

    async def fetch_web_data(
        self,
        url: str,
        session: Optional[ClientSession] = None
    ) -> str:
        """Fetch data from a web URL asynchronously.

        Args:
            url: URL to fetch data from
            session: Optional aiohttp session to reuse

        Returns:
            Response text

        Raises:
            DataFetchError: If fetching fails
        """
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

        own_session = session is None
        if own_session:
            session = ClientSession(timeout=self.timeout)

        try:
            logger.info(f"Fetching data from {url}")

            async with session.get(url, headers=headers) as response:
                if response.status != 200:
                    raise DataFetchError(
                        url,
                        f"HTTP {response.status}",
                        response.status
                    )

                text = await response.text()
                logger.info(f"Successfully fetched data from {url}")
                return text

        except ClientError as e:
            logger.error(f"Client error fetching {url}: {e}")
            raise DataFetchError(url, str(e))
        except asyncio.TimeoutError:
            logger.error(f"Timeout fetching {url}")
            raise DataFetchError(url, "Request timeout")
        except Exception as e:
            logger.error(f"Unexpected error fetching {url}: {e}")
            raise DataFetchError(url, f"Unexpected error: {e}")
        finally:
            if own_session:
                await session.close()

    def create_companies_from_symbols(
        self,
        symbols: List[str],
        use_predefined_names: bool = True
    ) -> List[Company]:
        """Create Company objects from symbols.

        Args:
            symbols: List of stock symbols
            use_predefined_names: Whether to use predefined company names

        Returns:
            List of Company objects

        Raises:
            ValidationError: If company data is invalid
        """
        companies = []

        for symbol in symbols:
            # Validate and normalize symbol
            validated_symbol = self.validator.validate_symbol(symbol)

            # Get company name
            if use_predefined_names:
                name = NASDAQ_100_COMPANIES.get(
                    validated_symbol,
                    f"Unknown Company ({validated_symbol})"
                )
            else:
                name = f"Company ({validated_symbol})"

            # Create and validate company
            company = Company(symbol=validated_symbol, name=name)
            self.validator.validate_company(company)
            companies.append(company)

        logger.info(f"Created {len(companies)} company objects")
        return companies

    async def scrape_from_file(
        self,
        symbols_file: Path,
        use_predefined_names: bool = True
    ) -> NasdaqData:
        """Scrape NASDAQ data using symbols from a file.

        Args:
            symbols_file: Path to file containing symbols
            use_predefined_names: Whether to use predefined company names

        Returns:
            NasdaqData object with scraped data

        Raises:
            FileOperationError: If file operations fail
            ValidationError: If data validation fails
        """
        # Read symbols from file
        symbols = await self.read_symbols_from_file(symbols_file)

        # Create companies from symbols
        companies = self.create_companies_from_symbols(
            symbols,
            use_predefined_names
        )

        # Sort companies by symbol
        companies.sort(key=lambda c: c.symbol)

        # Create NasdaqData object
        nasdaq_data = NasdaqData(
            companies=companies,
            source=self.source_url,
            scrape_date=datetime.now()
        )

        # Validate the complete data
        self.validator.validate_companies_list(nasdaq_data.companies)
        self.validator.validate_scrape_date(nasdaq_data.scrape_date)

        logger.info(f"Successfully scraped {nasdaq_data.total_companies} companies")
        return nasdaq_data

    async def scrape_from_web(self, url: Optional[str] = None) -> NasdaqData:
        """Scrape NASDAQ data from web (placeholder for future implementation).

        Args:
            url: URL to scrape from (uses default if not provided)

        Returns:
            NasdaqData object

        Raises:
            NotImplementedError: This feature is not yet implemented
        """
        # This is a placeholder for future web scraping implementation
        # For now, we'll raise NotImplementedError
        raise NotImplementedError(
            "Web scraping is not yet implemented. "
            "Please use scrape_from_file() with a symbols file."
        )

    async def save_to_json(
        self,
        nasdaq_data: NasdaqData,
        output_path: Path,
        indent: int = 2
    ) -> None:
        """Save NASDAQ data to JSON file asynchronously.

        Args:
            nasdaq_data: Data to save
            output_path: Path to output JSON file
            indent: JSON indentation level

        Raises:
            FileOperationError: If save operation fails
        """
        try:
            logger.info(f"Saving data to {output_path}")

            # Ensure parent directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Convert to JSON string
            json_data = nasdaq_data.to_json(indent=indent)

            # Write to file asynchronously
            async with aiofiles.open(output_path, "w", encoding="utf-8") as f:
                await f.write(json_data)

            logger.info(f"Successfully saved data to {output_path}")

        except (IOError, OSError) as e:
            logger.error(f"Failed to save file {output_path}: {e}")
            raise FileOperationError(
                "write",
                str(output_path),
                str(e)
            )

    async def load_from_json(self, json_path: Path) -> NasdaqData:
        """Load NASDAQ data from JSON file asynchronously.

        Args:
            json_path: Path to JSON file

        Returns:
            NasdaqData object

        Raises:
            FileOperationError: If load operation fails
            ValidationError: If loaded data is invalid
        """
        try:
            logger.info(f"Loading data from {json_path}")

            if not json_path.exists():
                raise FileOperationError(
                    "read",
                    str(json_path),
                    "File does not exist"
                )

            async with aiofiles.open(json_path, "r", encoding="utf-8") as f:
                content = await f.read()

            # Parse JSON
            data = json.loads(content)

            # Create NasdaqData from dictionary
            nasdaq_data = NasdaqData.from_dict(data)

            # Validate loaded data
            self.validator.validate_companies_list(nasdaq_data.companies)
            self.validator.validate_scrape_date(nasdaq_data.scrape_date)

            logger.info(f"Successfully loaded {nasdaq_data.total_companies} companies")
            return nasdaq_data

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in file {json_path}: {e}")
            raise FileOperationError(
                "read",
                str(json_path),
                f"Invalid JSON: {e}"
            )
        except (IOError, OSError) as e:
            logger.error(f"Failed to read file {json_path}: {e}")
            raise FileOperationError(
                "read",
                str(json_path),
                str(e)
            )
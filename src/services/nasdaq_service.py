"""Business logic service for NASDAQ-100 operations."""

import asyncio
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor

from ..core import NasdaqScraper
from ..models import Company, NasdaqData
from ..validators import NasdaqValidator
from ..utils.exceptions import (
    NasdaqScraperException,
    ValidationError,
    FileOperationError
)

logger = logging.getLogger(__name__)


class NasdaqService:
    """Service layer for NASDAQ-100 operations."""

    def __init__(
        self,
        data_dir: Optional[Path] = None,
        cache_duration_hours: int = 24
    ) -> None:
        """Initialize NASDAQ service.

        Args:
            data_dir: Directory for data storage
            cache_duration_hours: Hours to cache data before refresh
        """
        self.data_dir = data_dir or Path.cwd()
        self.cache_duration_hours = cache_duration_hours
        self.scraper = NasdaqScraper()
        self.validator = NasdaqValidator()
        self._cached_data: Optional[NasdaqData] = None
        self._cache_time: Optional[datetime] = None
        self._executor = ThreadPoolExecutor(max_workers=2)

        # Ensure data directory exists
        self.data_dir.mkdir(parents=True, exist_ok=True)

    @property
    def symbols_file(self) -> Path:
        """Get path to symbols file."""
        return self.data_dir / "clean_symbols.txt"

    @property
    def output_file(self) -> Path:
        """Get path to output JSON file."""
        return self.data_dir / "raw_nasdaq_data.json"

    @property
    def cache_file(self) -> Path:
        """Get path to cache file."""
        return self.data_dir / ".nasdaq_cache.json"

    def is_cache_valid(self) -> bool:
        """Check if cached data is still valid.

        Returns:
            True if cache is valid, False otherwise
        """
        if not self._cached_data or not self._cache_time:
            return False

        cache_age = datetime.now() - self._cache_time
        max_age = timedelta(hours=self.cache_duration_hours)

        return cache_age < max_age

    async def get_cached_data(self) -> Optional[NasdaqData]:
        """Get cached data if valid.

        Returns:
            Cached NasdaqData if valid, None otherwise
        """
        if self.is_cache_valid():
            logger.info("Using cached data")
            return self._cached_data

        # Try to load from cache file
        if self.cache_file.exists():
            try:
                cached = await self.scraper.load_from_json(self.cache_file)
                cache_age = datetime.now() - cached.scrape_date
                max_age = timedelta(hours=self.cache_duration_hours)

                if cache_age < max_age:
                    self._cached_data = cached
                    self._cache_time = cached.scrape_date
                    logger.info("Loaded valid data from cache file")
                    return cached
            except Exception as e:
                logger.warning(f"Failed to load cache file: {e}")

        return None

    async def update_cache(self, data: NasdaqData) -> None:
        """Update cached data.

        Args:
            data: Data to cache
        """
        self._cached_data = data
        self._cache_time = datetime.now()

        # Save to cache file
        try:
            await self.scraper.save_to_json(data, self.cache_file)
            logger.info("Updated cache file")
        except Exception as e:
            logger.warning(f"Failed to save cache file: {e}")

    async def scrape_and_save(
        self,
        use_cache: bool = True,
        force_refresh: bool = False
    ) -> NasdaqData:
        """Scrape NASDAQ data and save to file.

        Args:
            use_cache: Whether to use cached data if available
            force_refresh: Force refresh even if cache is valid

        Returns:
            Scraped NasdaqData

        Raises:
            FileOperationError: If file operations fail
            ValidationError: If data validation fails
        """
        # Check cache unless forced refresh
        if use_cache and not force_refresh:
            cached = await self.get_cached_data()
            if cached:
                return cached

        # Scrape fresh data
        logger.info("Scraping fresh NASDAQ data")

        if not self.symbols_file.exists():
            raise FileOperationError(
                "read",
                str(self.symbols_file),
                "Symbols file not found"
            )

        # Scrape from symbols file
        nasdaq_data = await self.scraper.scrape_from_file(self.symbols_file)

        # Save to output file
        await self.scraper.save_to_json(nasdaq_data, self.output_file)

        # Update cache
        if use_cache:
            await self.update_cache(nasdaq_data)

        logger.info(f"Successfully scraped and saved {nasdaq_data.total_companies} companies")
        return nasdaq_data

    async def get_all_companies(
        self,
        use_cache: bool = True
    ) -> List[Company]:
        """Get all NASDAQ-100 companies.

        Args:
            use_cache: Whether to use cached data

        Returns:
            List of all companies

        Raises:
            NasdaqScraperException: If operation fails
        """
        try:
            data = await self.scrape_and_save(use_cache=use_cache)
            return data.companies
        except Exception as e:
            logger.error(f"Failed to get companies: {e}")
            raise NasdaqScraperException(
                f"Failed to get companies: {e}"
            )

    async def get_company_by_symbol(
        self,
        symbol: str,
        use_cache: bool = True
    ) -> Optional[Company]:
        """Get company by symbol.

        Args:
            symbol: Stock symbol
            use_cache: Whether to use cached data

        Returns:
            Company if found, None otherwise

        Raises:
            ValidationError: If symbol is invalid
        """
        # Validate symbol
        validated_symbol = self.validator.validate_symbol(symbol)

        # Get data
        data = await self.scrape_and_save(use_cache=use_cache)

        # Find company
        return data.get_company_by_symbol(validated_symbol)

    async def search_companies(
        self,
        query: str,
        use_cache: bool = True
    ) -> List[Company]:
        """Search companies by name or symbol.

        Args:
            query: Search query
            use_cache: Whether to use cached data

        Returns:
            List of matching companies
        """
        if not query:
            return []

        query_lower = query.lower()
        data = await self.scrape_and_save(use_cache=use_cache)

        matches = []
        for company in data.companies:
            if (query_lower in company.symbol.lower() or
                query_lower in company.name.lower()):
                matches.append(company)

        return matches

    async def get_companies_sorted(
        self,
        sort_by: str = "symbol",
        use_cache: bool = True
    ) -> List[Company]:
        """Get companies sorted by field.

        Args:
            sort_by: Field to sort by ('symbol' or 'name')
            use_cache: Whether to use cached data

        Returns:
            Sorted list of companies

        Raises:
            ValidationError: If sort field is invalid
        """
        data = await self.scrape_and_save(use_cache=use_cache)
        return data.get_sorted_companies(by=sort_by)

    async def get_statistics(
        self,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """Get statistics about NASDAQ-100 data.

        Args:
            use_cache: Whether to use cached data

        Returns:
            Dictionary with statistics
        """
        data = await self.scrape_and_save(use_cache=use_cache)

        # Group companies by first letter
        by_letter: Dict[str, int] = {}
        for company in data.companies:
            first_letter = company.symbol[0]
            by_letter[first_letter] = by_letter.get(first_letter, 0) + 1

        # Find longest and shortest names
        sorted_by_name_length = sorted(
            data.companies,
            key=lambda c: len(c.name)
        )

        return {
            "total_companies": data.total_companies,
            "source": data.source,
            "scrape_date": data.scrape_date.isoformat(),
            "cache_valid": self.is_cache_valid(),
            "companies_by_first_letter": by_letter,
            "longest_company_name": {
                "name": sorted_by_name_length[-1].name,
                "symbol": sorted_by_name_length[-1].symbol,
                "length": len(sorted_by_name_length[-1].name)
            },
            "shortest_company_name": {
                "name": sorted_by_name_length[0].name,
                "symbol": sorted_by_name_length[0].symbol,
                "length": len(sorted_by_name_length[0].name)
            }
        }

    async def validate_symbols_file(self) -> Dict[str, Any]:
        """Validate the symbols file.

        Returns:
            Validation results

        Raises:
            FileOperationError: If file cannot be read
        """
        if not self.symbols_file.exists():
            raise FileOperationError(
                "read",
                str(self.symbols_file),
                "Symbols file not found"
            )

        # Read symbols
        symbols = await self.scraper.read_symbols_from_file(self.symbols_file)

        # Check against known symbols
        unknown = self.validator.get_unknown_symbols(symbols)
        known = [s for s in symbols if s not in unknown]

        return {
            "file_path": str(self.symbols_file),
            "total_symbols": len(symbols),
            "known_nasdaq_100": len(known),
            "unknown_symbols": unknown,
            "validation_passed": len(unknown) == 0,
            "duplicate_check_passed": len(symbols) == len(set(symbols))
        }

    async def refresh_data(self) -> NasdaqData:
        """Force refresh of data.

        Returns:
            Fresh NasdaqData

        Raises:
            NasdaqScraperException: If refresh fails
        """
        try:
            logger.info("Force refreshing NASDAQ data")
            return await self.scrape_and_save(
                use_cache=False,
                force_refresh=True
            )
        except Exception as e:
            logger.error(f"Failed to refresh data: {e}")
            raise NasdaqScraperException(
                f"Failed to refresh data: {e}"
            )

    async def export_to_csv(
        self,
        csv_path: Optional[Path] = None,
        use_cache: bool = True
    ) -> Path:
        """Export data to CSV file.

        Args:
            csv_path: Path for CSV file
            use_cache: Whether to use cached data

        Returns:
            Path to created CSV file

        Raises:
            FileOperationError: If export fails
        """
        import csv
        import aiofiles

        csv_path = csv_path or self.data_dir / "nasdaq_100.csv"

        try:
            data = await self.scrape_and_save(use_cache=use_cache)

            # Prepare CSV data
            rows = []
            rows.append(["Symbol", "Company Name", "Scrape Date"])
            for company in data.companies:
                rows.append([
                    company.symbol,
                    company.name,
                    data.scrape_date.isoformat()
                ])

            # Write CSV asynchronously
            async with aiofiles.open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(await f.__aenter__())
                for row in rows:
                    await f.write(",".join([f'"{cell}"' for cell in row]) + "\n")

            logger.info(f"Exported data to {csv_path}")
            return csv_path

        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            raise FileOperationError(
                "write",
                str(csv_path),
                str(e)
            )

    def __del__(self) -> None:
        """Cleanup resources."""
        if hasattr(self, "_executor"):
            self._executor.shutdown(wait=False)
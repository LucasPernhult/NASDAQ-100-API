"""Validators for NASDAQ data."""

import re
from typing import List, Optional, Set
from datetime import datetime

from ..utils.exceptions import ValidationError
from ..models.company import Company, NASDAQ_100_COMPANIES


class NasdaqValidator:
    """Validator for NASDAQ-100 data."""

    # Valid NASDAQ symbol pattern: 1-5 uppercase letters
    SYMBOL_PATTERN = re.compile(r"^[A-Z]{1,5}$")

    # Minimum and maximum expected companies in NASDAQ-100
    MIN_COMPANIES = 90  # Allow some flexibility
    MAX_COMPANIES = 110  # Allow for temporary additions

    @classmethod
    def validate_symbol(cls, symbol: str) -> str:
        """Validate and normalize a stock symbol.

        Args:
            symbol: Stock symbol to validate

        Returns:
            Normalized (uppercase) symbol

        Raises:
            ValidationError: If symbol is invalid
        """
        if not symbol:
            raise ValidationError("symbol", symbol, "Symbol cannot be empty")

        # Normalize to uppercase
        normalized_symbol = symbol.strip().upper()

        # Check pattern
        if not cls.SYMBOL_PATTERN.match(normalized_symbol):
            raise ValidationError(
                "symbol",
                symbol,
                "Symbol must be 1-5 uppercase letters"
            )

        return normalized_symbol

    @classmethod
    def validate_company_name(cls, name: str) -> str:
        """Validate company name.

        Args:
            name: Company name to validate

        Returns:
            Cleaned company name

        Raises:
            ValidationError: If name is invalid
        """
        if not name:
            raise ValidationError("name", name, "Company name cannot be empty")

        # Clean whitespace
        cleaned_name = " ".join(name.split())

        # Check minimum length
        if len(cleaned_name) < 2:
            raise ValidationError(
                "name",
                name,
                "Company name must be at least 2 characters"
            )

        # Check maximum length
        if len(cleaned_name) > 200:
            raise ValidationError(
                "name",
                name,
                "Company name cannot exceed 200 characters"
            )

        return cleaned_name

    @classmethod
    def validate_company(cls, company: Company) -> None:
        """Validate a Company object.

        Args:
            company: Company to validate

        Raises:
            ValidationError: If company data is invalid
        """
        cls.validate_symbol(company.symbol)
        cls.validate_company_name(company.name)

    @classmethod
    def validate_symbol_list(cls, symbols: List[str]) -> List[str]:
        """Validate a list of symbols.

        Args:
            symbols: List of stock symbols

        Returns:
            List of validated, normalized symbols

        Raises:
            ValidationError: If any symbol is invalid or list is invalid
        """
        if not symbols:
            raise ValidationError(
                "symbols",
                symbols,
                "Symbol list cannot be empty"
            )

        # Check for reasonable count
        if len(symbols) < cls.MIN_COMPANIES:
            raise ValidationError(
                "symbols",
                len(symbols),
                f"Too few companies: expected at least {cls.MIN_COMPANIES}"
            )

        if len(symbols) > cls.MAX_COMPANIES:
            raise ValidationError(
                "symbols",
                len(symbols),
                f"Too many companies: expected at most {cls.MAX_COMPANIES}"
            )

        # Validate each symbol and check for duplicates
        validated_symbols: List[str] = []
        seen_symbols: Set[str] = set()

        for symbol in symbols:
            validated = cls.validate_symbol(symbol)

            if validated in seen_symbols:
                raise ValidationError(
                    "symbols",
                    validated,
                    f"Duplicate symbol found: {validated}"
                )

            seen_symbols.add(validated)
            validated_symbols.append(validated)

        return validated_symbols

    @classmethod
    def validate_companies_list(cls, companies: List[Company]) -> None:
        """Validate a list of Company objects.

        Args:
            companies: List of companies to validate

        Raises:
            ValidationError: If validation fails
        """
        if not companies:
            raise ValidationError(
                "companies",
                companies,
                "Company list cannot be empty"
            )

        # Check count
        if len(companies) < cls.MIN_COMPANIES:
            raise ValidationError(
                "companies",
                len(companies),
                f"Too few companies: expected at least {cls.MIN_COMPANIES}"
            )

        if len(companies) > cls.MAX_COMPANIES:
            raise ValidationError(
                "companies",
                len(companies),
                f"Too many companies: expected at most {cls.MAX_COMPANIES}"
            )

        # Validate each company and check for duplicates
        seen_symbols: Set[str] = set()

        for company in companies:
            cls.validate_company(company)

            if company.symbol in seen_symbols:
                raise ValidationError(
                    "companies",
                    company.symbol,
                    f"Duplicate company symbol: {company.symbol}"
                )

            seen_symbols.add(company.symbol)

    @classmethod
    def validate_scrape_date(cls, scrape_date: datetime) -> None:
        """Validate scrape date.

        Args:
            scrape_date: Date to validate

        Raises:
            ValidationError: If date is invalid
        """
        now = datetime.now()

        # Check if date is not in the future
        if scrape_date > now:
            raise ValidationError(
                "scrape_date",
                scrape_date.isoformat(),
                "Scrape date cannot be in the future"
            )

        # Check if date is not too old (e.g., more than 1 year)
        max_age_days = 365
        if (now - scrape_date).days > max_age_days:
            raise ValidationError(
                "scrape_date",
                scrape_date.isoformat(),
                f"Scrape date is too old (more than {max_age_days} days)"
            )

    @classmethod
    def validate_source_url(cls, source: str) -> None:
        """Validate source URL.

        Args:
            source: Source URL to validate

        Raises:
            ValidationError: If source is invalid
        """
        if not source:
            raise ValidationError("source", source, "Source URL cannot be empty")

        # Basic URL validation
        url_pattern = re.compile(
            r"^https?://"  # http:// or https://
            r"(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}"  # domain
            r"(?:/[^/\s]*)*$"  # path
        )

        if not url_pattern.match(source):
            raise ValidationError(
                "source",
                source,
                "Invalid source URL format"
            )

    @classmethod
    def is_known_nasdaq_symbol(cls, symbol: str) -> bool:
        """Check if symbol is a known NASDAQ-100 company.

        Args:
            symbol: Stock symbol to check

        Returns:
            True if symbol is in known NASDAQ-100 list
        """
        return symbol.upper() in NASDAQ_100_COMPANIES

    @classmethod
    def get_unknown_symbols(cls, symbols: List[str]) -> List[str]:
        """Get list of symbols not in known NASDAQ-100 list.

        Args:
            symbols: List of symbols to check

        Returns:
            List of unknown symbols
        """
        return [
            symbol for symbol in symbols
            if not cls.is_known_nasdaq_symbol(symbol)
        ]

    @classmethod
    def suggest_company_name(cls, symbol: str) -> Optional[str]:
        """Suggest company name for a symbol.

        Args:
            symbol: Stock symbol

        Returns:
            Company name if known, None otherwise
        """
        return NASDAQ_100_COMPANIES.get(symbol.upper())
"""Custom exceptions for NASDAQ-100 scraper."""

from typing import Optional


class NasdaqScraperException(Exception):
    """Base exception for NASDAQ scraper."""

    def __init__(self, message: str, details: Optional[dict] = None) -> None:
        """Initialize exception with message and optional details.

        Args:
            message: Error message
            details: Optional dictionary with additional error details
        """
        super().__init__(message)
        self.details = details or {}


class ValidationError(NasdaqScraperException):
    """Raised when data validation fails."""

    def __init__(self, field: str, value: any, reason: str) -> None:
        """Initialize validation error.

        Args:
            field: Field that failed validation
            value: The invalid value
            reason: Reason for validation failure
        """
        message = f"Validation failed for field '{field}': {reason}"
        details = {"field": field, "value": value, "reason": reason}
        super().__init__(message, details)


class DataFetchError(NasdaqScraperException):
    """Raised when data fetching fails."""

    def __init__(self, source: str, reason: str, status_code: Optional[int] = None) -> None:
        """Initialize data fetch error.

        Args:
            source: Source of data (URL, file path, etc.)
            reason: Reason for fetch failure
            status_code: Optional HTTP status code
        """
        message = f"Failed to fetch data from {source}: {reason}"
        details = {"source": source, "reason": reason}
        if status_code:
            details["status_code"] = status_code
        super().__init__(message, details)


class FileOperationError(NasdaqScraperException):
    """Raised when file operations fail."""

    def __init__(self, operation: str, file_path: str, reason: str) -> None:
        """Initialize file operation error.

        Args:
            operation: Type of operation (read, write, etc.)
            file_path: Path to the file
            reason: Reason for operation failure
        """
        message = f"File {operation} operation failed for '{file_path}': {reason}"
        details = {"operation": operation, "file_path": file_path, "reason": reason}
        super().__init__(message, details)


class ConfigurationError(NasdaqScraperException):
    """Raised when configuration is invalid or missing."""

    def __init__(self, config_item: str, reason: str) -> None:
        """Initialize configuration error.

        Args:
            config_item: Configuration item that has an issue
            reason: Reason for configuration error
        """
        message = f"Configuration error for '{config_item}': {reason}"
        details = {"config_item": config_item, "reason": reason}
        super().__init__(message, details)


class ScrapingError(NasdaqScraperException):
    """Raised when web scraping operations fail."""

    def __init__(self, url: str, reason: str, element: Optional[str] = None) -> None:
        """Initialize scraping error.

        Args:
            url: URL being scraped
            reason: Reason for scraping failure
            element: Optional HTML element that caused the issue
        """
        message = f"Scraping failed for URL '{url}': {reason}"
        details = {"url": url, "reason": reason}
        if element:
            details["element"] = element
        super().__init__(message, details)
"""Company data endpoints for NASDAQ-100 API."""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.services.nasdaq_service import NasdaqService
from src.models.company import Company
from src.utils.exceptions import (
    NasdaqScraperException,
    ValidationError,
    FileOperationError
)

from ..models.schemas import (
    CompanyResponse,
    NasdaqDataResponse,
    StatisticsResponse,
    ValidationResponse
)
from ..dependencies import get_nasdaq_service


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Companies"])


@router.get("/companies", response_model=NasdaqDataResponse)
async def get_all_companies(
    use_cache: bool = Query(default=True, description="Use cached data if available"),
    sort_by: Optional[str] = Query(default=None, description="Sort by 'symbol' or 'name'"),
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service)
) -> NasdaqDataResponse:
    """Get all NASDAQ-100 companies.

    Returns the complete list of NASDAQ-100 companies with their symbols and names.
    By default, uses cached data if available and valid.

    Args:
        use_cache: Whether to use cached data if available
        sort_by: Optional field to sort by ('symbol' or 'name')
        nasdaq_service: Injected NasdaqService

    Returns:
        NasdaqDataResponse with all companies

    Raises:
        HTTPException: If data cannot be retrieved
    """
    try:
        # Get the data
        data = await nasdaq_service.scrape_and_save(use_cache=use_cache)

        # Sort if requested
        companies = data.companies
        if sort_by:
            if sort_by not in ["symbol", "name"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "error": "INVALID_SORT_FIELD",
                        "message": f"Invalid sort field: {sort_by}. Use 'symbol' or 'name'"
                    }
                )
            companies = data.get_sorted_companies(by=sort_by)

        # Convert to response model
        company_responses = [
            CompanyResponse(symbol=c.symbol, name=c.name)
            for c in companies
        ]

        return NasdaqDataResponse(
            source=data.source,
            scrape_date=data.scrape_date,
            total_companies=data.total_companies,
            companies=company_responses
        )

    except FileOperationError as e:
        logger.error(f"File operation error: {e}")
        if "not found" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": "DATA_NOT_FOUND",
                    "message": "No data available. Please trigger a scrape first.",
                    "details": e.details
                }
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "FILE_OPERATION_ERROR",
                "message": str(e),
                "details": e.details
            }
        )

    except Exception as e:
        logger.error(f"Unexpected error getting companies: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_ERROR",
                "message": f"Failed to get companies: {str(e)}"
            }
        )


@router.get("/companies/{symbol}", response_model=CompanyResponse)
async def get_company_by_symbol(
    symbol: str,
    use_cache: bool = Query(default=True, description="Use cached data if available"),
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service)
) -> CompanyResponse:
    """Get a specific company by symbol.

    Retrieves information for a single company identified by its stock symbol.

    Args:
        symbol: Stock ticker symbol (e.g., AAPL, MSFT)
        use_cache: Whether to use cached data if available
        nasdaq_service: Injected NasdaqService

    Returns:
        CompanyResponse with company information

    Raises:
        HTTPException: If company not found or error occurs
    """
    try:
        company = await nasdaq_service.get_company_by_symbol(
            symbol=symbol,
            use_cache=use_cache
        )

        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": "COMPANY_NOT_FOUND",
                    "message": f"Company with symbol '{symbol.upper()}' not found",
                    "details": {"symbol": symbol.upper()}
                }
            )

        return CompanyResponse(
            symbol=company.symbol,
            name=company.name
        )

    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "VALIDATION_ERROR",
                "message": str(e),
                "details": e.details
            }
        )

    except HTTPException:
        raise  # Re-raise HTTP exceptions

    except Exception as e:
        logger.error(f"Unexpected error getting company {symbol}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_ERROR",
                "message": f"Failed to get company: {str(e)}"
            }
        )


@router.get("/companies/search/{query}", response_model=List[CompanyResponse])
async def search_companies(
    query: str,
    use_cache: bool = Query(default=True, description="Use cached data if available"),
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service)
) -> List[CompanyResponse]:
    """Search companies by name or symbol.

    Performs a case-insensitive search for companies matching the query
    in either their symbol or name.

    Args:
        query: Search query string
        use_cache: Whether to use cached data if available
        nasdaq_service: Injected NasdaqService

    Returns:
        List of matching companies

    Raises:
        HTTPException: If search fails
    """
    try:
        if not query or not query.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "INVALID_QUERY",
                    "message": "Search query cannot be empty"
                }
            )

        companies = await nasdaq_service.search_companies(
            query=query.strip(),
            use_cache=use_cache
        )

        return [
            CompanyResponse(symbol=c.symbol, name=c.name)
            for c in companies
        ]

    except HTTPException:
        raise  # Re-raise HTTP exceptions

    except Exception as e:
        logger.error(f"Unexpected error searching companies: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_ERROR",
                "message": f"Failed to search companies: {str(e)}"
            }
        )


@router.get("/statistics", response_model=StatisticsResponse)
async def get_statistics(
    use_cache: bool = Query(default=True, description="Use cached data if available"),
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service)
) -> StatisticsResponse:
    """Get statistics about NASDAQ-100 data.

    Returns various statistics about the scraped data including company
    distribution, longest/shortest names, etc.

    Args:
        use_cache: Whether to use cached data if available
        nasdaq_service: Injected NasdaqService

    Returns:
        StatisticsResponse with detailed statistics

    Raises:
        HTTPException: If statistics cannot be retrieved
    """
    try:
        stats = await nasdaq_service.get_statistics(use_cache=use_cache)
        return StatisticsResponse(**stats)

    except FileOperationError as e:
        logger.error(f"File operation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "DATA_NOT_FOUND",
                "message": "No data available for statistics. Please trigger a scrape first.",
                "details": e.details
            }
        )

    except Exception as e:
        logger.error(f"Unexpected error getting statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_ERROR",
                "message": f"Failed to get statistics: {str(e)}"
            }
        )


@router.get("/validate", response_model=ValidationResponse)
async def validate_symbols(
    nasdaq_service: NasdaqService = Depends(get_nasdaq_service)
) -> ValidationResponse:
    """Validate the symbols file.

    Checks the symbols file for validity, including verification against
    known NASDAQ-100 symbols and duplicate detection.

    Args:
        nasdaq_service: Injected NasdaqService

    Returns:
        ValidationResponse with validation results

    Raises:
        HTTPException: If validation cannot be performed
    """
    try:
        validation_result = await nasdaq_service.validate_symbols_file()
        return ValidationResponse(**validation_result)

    except FileOperationError as e:
        logger.error(f"File operation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "FILE_NOT_FOUND",
                "message": str(e),
                "details": e.details
            }
        )

    except Exception as e:
        logger.error(f"Unexpected error validating symbols: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "INTERNAL_ERROR",
                "message": f"Failed to validate symbols: {str(e)}"
            }
        )
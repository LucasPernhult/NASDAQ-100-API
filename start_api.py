"""Startup script for NASDAQ-100 Scraper API."""

import sys
import logging
import argparse
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))


def main():
    """Main entry point for starting the API server."""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Start NASDAQ-100 Scraper API")
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="Host to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=7654,
        help="Port to bind to (default: 7654)"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of worker processes (default: 1)"
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="info",
        choices=["critical", "error", "warning", "info", "debug"],
        help="Log level (default: info)"
    )

    args = parser.parse_args()

    # Configure logging
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    logger = logging.getLogger(__name__)

    # Import uvicorn
    try:
        import uvicorn
    except ImportError:
        logger.error("uvicorn is not installed. Please install it with: pip install uvicorn")
        sys.exit(1)

    # Check if required directories exist
    data_dir = Path("E:/Trading-Bot-Code/scraping-nasdaq-100/data")
    if not data_dir.exists():
        logger.info(f"Creating data directory: {data_dir}")
        data_dir.mkdir(parents=True, exist_ok=True)

    # Check if symbols file exists
    symbols_file = data_dir / "clean_symbols.txt"
    if not symbols_file.exists():
        logger.warning(
            f"Symbols file not found at {symbols_file}. "
            "Creating default symbols file with NASDAQ-100 companies..."
        )
        create_default_symbols_file(symbols_file)

    # Log startup information
    logger.info("=" * 60)
    logger.info("NASDAQ-100 Scraper API")
    logger.info("=" * 60)
    logger.info(f"Host: {args.host}")
    logger.info(f"Port: {args.port}")
    logger.info(f"Workers: {args.workers}")
    logger.info(f"Auto-reload: {args.reload}")
    logger.info(f"Log level: {args.log_level}")
    logger.info(f"Data directory: {data_dir}")
    logger.info("=" * 60)
    logger.info(f"API will be available at: http://{args.host if args.host != '0.0.0.0' else 'localhost'}:{args.port}")
    logger.info(f"Documentation: http://{args.host if args.host != '0.0.0.0' else 'localhost'}:{args.port}/docs")
    logger.info("=" * 60)

    # Run the server
    try:
        uvicorn.run(
            "api.main:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            workers=args.workers if not args.reload else 1,  # Can't use multiple workers with reload
            log_level=args.log_level,
            access_log=True
        )
    except KeyboardInterrupt:
        logger.info("\nShutting down API server...")
    except Exception as e:
        logger.error(f"Failed to start API server: {e}")
        sys.exit(1)


def create_default_symbols_file(file_path: Path):
    """Create a default symbols file with NASDAQ-100 companies.

    Args:
        file_path: Path where to create the symbols file
    """
    # Import the predefined NASDAQ-100 companies
    from src.models.company import NASDAQ_100_COMPANIES

    try:
        # Write symbols to file
        with open(file_path, 'w') as f:
            for symbol in sorted(NASDAQ_100_COMPANIES.keys()):
                f.write(f"{symbol}\n")

        logger = logging.getLogger(__name__)
        logger.info(f"Created symbols file with {len(NASDAQ_100_COMPANIES)} companies")

    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to create symbols file: {e}")
        raise


if __name__ == "__main__":
    main()
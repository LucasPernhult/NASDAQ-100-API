# NASDAQ-100 Scraper REST API

A lightweight REST API for scraping and serving NASDAQ-100 company data. This service fetches real-time stock information from Yahoo Finance and provides it through simple HTTP endpoints.

## Quick Start

### Installation

1. Install Python 3.8 or higher
2. Install dependencies:

```bash
pip install -r requirements.txt
```

### Running the API

Start the API server:

```bash
python start_api.py
```

The API will be available at `http://localhost:7654`

## API Endpoints

### Health & Status

- `GET /health` - Check if the API is running
- `GET /api/v1/status` - Get detailed API status

### Company Data

- `GET /api/v1/companies` - List all NASDAQ-100 companies
- `GET /api/v1/companies/{symbol}` - Get data for a specific company
- `GET /api/v1/companies/search?q={query}` - Search companies by name or symbol

### Data Management

- `POST /api/v1/scrape` - Trigger a fresh data scrape from Yahoo Finance
- `GET /api/v1/scrape/status` - Check the status of ongoing scrape operation

### API Documentation

- `GET /docs` - Interactive Swagger UI documentation
- `GET /redoc` - Alternative ReDoc documentation

## Project Structure

```
scraping-nasdaq-100/
├── api/                    # REST API implementation
│   ├── main.py            # FastAPI application setup
│   ├── dependencies.py    # Shared API dependencies
│   ├── middleware/        # Request/response middleware
│   ├── models/           # API request/response models
│   └── routes/           # API endpoint handlers
├── src/                   # Core scraping logic
│   ├── core/             # Main scraper implementation
│   ├── models/           # Data models for stocks
│   ├── services/         # Yahoo Finance integration
│   ├── utils/            # Helper functions
│   └── validators/       # Data validation
├── data/                  # Scraped data storage
│   ├── cleaned_nasdaq_data.json  # Processed company data
│   ├── clean_symbols.txt          # NASDAQ-100 ticker symbols
│   └── .nasdaq_cache.json         # Cached scraping results
├── start_api.py          # Main entry point to run the API
└── requirements.txt      # Python dependencies
```

## File Descriptions

### API Files (`/api`)

- **main.py** - Initializes the FastAPI application, configures CORS, and registers all routes
- **dependencies.py** - Provides shared dependencies like scraper instances for dependency injection
- **middleware/cors.py** - Handles Cross-Origin Resource Sharing for browser requests
- **models/responses.py** - Defines API response schemas (CompanyResponse, ScrapeStatus, etc.)
- **routes/companies.py** - Handles all company-related endpoints (list, search, get by symbol)
- **routes/scraper.py** - Manages scraping operations (trigger scrape, check status)
- **routes/health.py** - Provides health check and status endpoints

### Scraping Logic (`/src`)

- **core/scraper.py** - Main orchestrator that coordinates the entire scraping process
- **core/symbols.py** - Manages NASDAQ-100 symbol list and validation
- **models/stock.py** - Defines the Stock data model with all company attributes
- **services/yahoo_finance.py** - Fetches real-time data from Yahoo Finance API
- **services/data_processor.py** - Cleans and normalizes scraped data
- **utils/logger.py** - Centralized logging configuration
- **utils/cache.py** - Implements caching to reduce API calls
- **validators/stock_validator.py** - Validates scraped data integrity

### Data Files (`/data`)

- **cleaned_nasdaq_data.json** - Final processed company data ready for API consumption
- **clean_symbols.txt** - List of valid NASDAQ-100 ticker symbols (one per line)
- **.nasdaq_cache.json** - Temporary cache to avoid redundant scraping

### Root Files

- **start_api.py** - Entry point that starts the FastAPI server with Uvicorn
- **requirements.txt** - Lists all Python packages needed (fastapi, uvicorn, yfinance, etc.)

## Basic Usage Examples

### Get all companies

```bash
curl http://localhost:7654/api/v1/companies
```

### Get specific company

```bash
curl http://localhost:7654/api/v1/companies/AAPL
```

### Search companies

```bash
curl http://localhost:7654/api/v1/companies/search?q=microsoft
```

### Trigger fresh data scrape

```bash
curl -X POST http://localhost:7654/api/v1/scrape
```

## Requirements

- Python 3.8+
- Internet connection for scraping Yahoo Finance
- ~100MB disk space for cached data

## Notes

- Initial scrape may take 5-10 minutes for all 100+ companies
- Data is cached to improve performance
- API runs on port 8000 by default (configurable in start_api.py)

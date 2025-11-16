"""Data models for NASDAQ-100 companies."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional
import json


@dataclass
class Company:
    """Represents a NASDAQ-100 company."""

    symbol: str
    name: str

    def __post_init__(self) -> None:
        """Validate company data after initialization."""
        if not self.symbol:
            raise ValueError("Company symbol cannot be empty")
        if not self.name:
            raise ValueError("Company name cannot be empty")
        # Ensure symbol is uppercase
        self.symbol = self.symbol.upper()

    def to_dict(self) -> Dict[str, str]:
        """Convert company to dictionary representation.

        Returns:
            Dictionary with company data
        """
        return {
            "symbol": self.symbol,
            "name": self.name
        }

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "Company":
        """Create Company instance from dictionary.

        Args:
            data: Dictionary containing company data

        Returns:
            Company instance

        Raises:
            KeyError: If required fields are missing
            ValueError: If data is invalid
        """
        return cls(
            symbol=data["symbol"],
            name=data["name"]
        )

    def __repr__(self) -> str:
        """String representation of Company."""
        return f"Company(symbol='{self.symbol}', name='{self.name}')"

    def __str__(self) -> str:
        """User-friendly string representation."""
        return f"{self.name} ({self.symbol})"


@dataclass
class NasdaqData:
    """Represents scraped NASDAQ-100 data."""

    companies: List[Company]
    source: str
    scrape_date: datetime
    total_companies: Optional[int] = None

    def __post_init__(self) -> None:
        """Calculate total companies if not provided."""
        if self.total_companies is None:
            self.total_companies = len(self.companies)

    def to_dict(self) -> Dict:
        """Convert to dictionary representation.

        Returns:
            Dictionary with all NASDAQ data
        """
        return {
            "source": self.source,
            "scrape_date": self.scrape_date.isoformat(),
            "total_companies": self.total_companies,
            "companies": [company.to_dict() for company in self.companies]
        }

    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string.

        Args:
            indent: Number of spaces for indentation

        Returns:
            JSON string representation
        """
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict) -> "NasdaqData":
        """Create NasdaqData instance from dictionary.

        Args:
            data: Dictionary containing NASDAQ data

        Returns:
            NasdaqData instance

        Raises:
            KeyError: If required fields are missing
            ValueError: If data is invalid
        """
        companies = [Company.from_dict(c) for c in data["companies"]]
        scrape_date = datetime.fromisoformat(data["scrape_date"])

        return cls(
            companies=companies,
            source=data["source"],
            scrape_date=scrape_date,
            total_companies=data.get("total_companies")
        )

    def get_company_by_symbol(self, symbol: str) -> Optional[Company]:
        """Get company by symbol.

        Args:
            symbol: Company symbol to search for

        Returns:
            Company if found, None otherwise
        """
        symbol_upper = symbol.upper()
        for company in self.companies:
            if company.symbol == symbol_upper:
                return company
        return None

    def get_sorted_companies(self, by: str = "symbol") -> List[Company]:
        """Get sorted list of companies.

        Args:
            by: Sort by 'symbol' or 'name'

        Returns:
            Sorted list of companies

        Raises:
            ValueError: If invalid sort field
        """
        if by == "symbol":
            return sorted(self.companies, key=lambda c: c.symbol)
        elif by == "name":
            return sorted(self.companies, key=lambda c: c.name)
        else:
            raise ValueError(f"Invalid sort field: {by}. Use 'symbol' or 'name'")

    def __repr__(self) -> str:
        """String representation of NasdaqData."""
        return (
            f"NasdaqData(companies={self.total_companies}, "
            f"source='{self.source}', "
            f"scrape_date='{self.scrape_date.isoformat()}')"
        )


# Predefined NASDAQ-100 company mappings
NASDAQ_100_COMPANIES: Dict[str, str] = {
    "AAPL": "Apple Inc.",
    "ABNB": "Airbnb, Inc.",
    "ADBE": "Adobe Inc.",
    "ADI": "Analog Devices, Inc.",
    "ADP": "Automatic Data Processing, Inc.",
    "ADSK": "Autodesk, Inc.",
    "AEP": "American Electric Power Company, Inc.",
    "AMAT": "Applied Materials, Inc.",
    "AMD": "Advanced Micro Devices, Inc.",
    "AMGN": "Amgen Inc.",
    "AMZN": "Amazon.com, Inc.",
    "ANSS": "ANSYS, Inc.",
    "APP": "AppLovin Corporation",
    "ARM": "Arm Holdings plc",
    "ASML": "ASML Holding N.V.",
    "AVGO": "Broadcom Inc.",
    "AXON": "Axon Enterprise, Inc.",
    "AZN": "AstraZeneca PLC",
    "BIIB": "Biogen Inc.",
    "BKNG": "Booking Holdings Inc.",
    "BKR": "Baker Hughes Company",
    "CCEP": "Coca-Cola Europacific Partners PLC",
    "CDNS": "Cadence Design Systems, Inc.",
    "CDW": "CDW Corporation",
    "CEG": "Constellation Energy Corporation",
    "CHTR": "Charter Communications, Inc.",
    "CMCSA": "Comcast Corporation",
    "COST": "Costco Wholesale Corporation",
    "CPRT": "Copart, Inc.",
    "CRWD": "CrowdStrike Holdings, Inc.",
    "CSCO": "Cisco Systems, Inc.",
    "CSGP": "CoStar Group, Inc.",
    "CSX": "CSX Corporation",
    "CTAS": "Cintas Corporation",
    "CTSH": "Cognizant Technology Solutions Corporation",
    "DASH": "DoorDash, Inc.",
    "DDOG": "Datadog, Inc.",
    "DXCM": "DexCom, Inc.",
    "EA": "Electronic Arts Inc.",
    "EXC": "Exelon Corporation",
    "FANG": "Diamondback Energy, Inc.",
    "FAST": "Fastenal Company",
    "FTNT": "Fortinet, Inc.",
    "GEHC": "GE HealthCare Technologies Inc.",
    "GFS": "GlobalFoundries Inc.",
    "GILD": "Gilead Sciences, Inc.",
    "GOOG": "Alphabet Inc. (Class C)",
    "GOOGL": "Alphabet Inc. (Class A)",
    "HON": "Honeywell International Inc.",
    "IDXX": "IDEXX Laboratories, Inc.",
    "INTC": "Intel Corporation",
    "INTU": "Intuit Inc.",
    "ISRG": "Intuitive Surgical, Inc.",
    "KDP": "Keurig Dr Pepper Inc.",
    "KHC": "The Kraft Heinz Company",
    "KLAC": "KLA Corporation",
    "LIN": "Linde plc",
    "LRCX": "Lam Research Corporation",
    "LULU": "Lululemon Athletica Inc.",
    "MAR": "Marriott International, Inc.",
    "MCHP": "Microchip Technology Incorporated",
    "MDLZ": "Mondelez International, Inc.",
    "MELI": "MercadoLibre, Inc.",
    "META": "Meta Platforms, Inc.",
    "MNST": "Monster Beverage Corporation",
    "MRVL": "Marvell Technology, Inc.",
    "MSFT": "Microsoft Corporation",
    "MSTR": "MicroStrategy Incorporated",
    "MU": "Micron Technology, Inc.",
    "NFLX": "Netflix, Inc.",
    "NVDA": "NVIDIA Corporation",
    "NXPI": "NXP Semiconductors N.V.",
    "ODFL": "Old Dominion Freight Line, Inc.",
    "ON": "ON Semiconductor Corporation",
    "ORLY": "O'Reilly Automotive, Inc.",
    "PANW": "Palo Alto Networks, Inc.",
    "PAYX": "Paychex, Inc.",
    "PCAR": "PACCAR Inc",
    "PDD": "PDD Holdings Inc.",
    "PEP": "PepsiCo, Inc.",
    "PLTR": "Palantir Technologies Inc.",
    "PYPL": "PayPal Holdings, Inc.",
    "QCOM": "QUALCOMM Incorporated",
    "REGN": "Regeneron Pharmaceuticals, Inc.",
    "ROP": "Roper Technologies, Inc.",
    "ROST": "Ross Stores, Inc.",
    "SBUX": "Starbucks Corporation",
    "SHOP": "Shopify Inc.",
    "SNPS": "Synopsys, Inc.",
    "TEAM": "Atlassian Corporation",
    "TMUS": "T-Mobile US, Inc.",
    "TRI": "Thomson Reuters Corporation",
    "TSLA": "Tesla, Inc.",
    "TTD": "The Trade Desk, Inc.",
    "TTWO": "Take-Two Interactive Software, Inc.",
    "TXN": "Texas Instruments Incorporated",
    "VRSK": "Verisk Analytics, Inc.",
    "VRTX": "Vertex Pharmaceuticals Incorporated",
    "WBD": "Warner Bros. Discovery, Inc.",
    "WDAY": "Workday, Inc.",
    "XEL": "Xcel Energy Inc.",
    "ZS": "Zscaler, Inc."
}
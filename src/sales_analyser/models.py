"""Domain models and exception hierarchy for Sales Analyser."""

from dataclasses import dataclass
from decimal import Decimal


class SalesAnalyserError(Exception):
    """Base exception for recoverable Sales Analyser errors."""


class UnsupportedFormatError(SalesAnalyserError):
    """Raised when an input or output file format is unsupported."""


class InputReadError(SalesAnalyserError):
    """Raised when an input file cannot be read or is structurally malformed."""


class ExportError(SalesAnalyserError):
    """Raised when exporting the summary report fails."""


class InvalidOptionError(SalesAnalyserError):
    """Raised when an invalid CLI or analysis option value is supplied."""


@dataclass(frozen=True)
class RawRecord:
    """Raw unvalidated record extracted by a SalesReader."""

    row_number: int
    data: object
    location_type: str = "row"
    strict_types: bool = False


@dataclass(frozen=True)
class SaleRecord:
    """Validated sales record."""

    product: str
    quantity: int
    unit_price: Decimal


@dataclass(frozen=True)
class ProductSummary:
    """Aggregated sales metrics for a single product."""

    product: str
    total_quantity: int
    total_revenue: Decimal


@dataclass(frozen=True)
class ValidationError:
    """Details about an individual record skipped during validation."""

    row_number: int
    reason: str
    location_type: str = "row"

    def format_message(self) -> str:
        """Return a human-readable warning message suitable for stderr."""
        return f"Skipped invalid record ({self.location_type} {self.row_number}): {self.reason}"


@dataclass(frozen=True)
class AnalysisResult:
    """Outcome of a complete sales analysis pipeline run."""

    summaries: tuple[ProductSummary, ...]
    errors: tuple[ValidationError, ...]
    valid_count: int

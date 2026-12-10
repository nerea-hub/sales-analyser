"""Pure domain aggregation logic for validated sales records."""

from collections import defaultdict
from collections.abc import Sequence
from decimal import Decimal, ROUND_HALF_UP

from sales_analyser.models import InvalidOptionError, ProductSummary, SaleRecord

_TWO_DECIMAL_PLACES = Decimal("0.01")


def validate_min_revenue(min_revenue: Decimal | None) -> Decimal | None:
    """Validate an optional minimum revenue threshold (must be a finite Decimal >= 0)."""
    if min_revenue is None:
        return None
    if not isinstance(min_revenue, Decimal) or not min_revenue.is_finite() or min_revenue < Decimal("0"):
        raise InvalidOptionError(
            "min_revenue must be a finite decimal greater than or equal to 0"
        )
    return min_revenue


class SalesAggregator:
    """Aggregates validated SaleRecord objects by product with exact Decimal arithmetic."""

    def aggregate(
        self,
        records: Sequence[SaleRecord],
        *,
        min_revenue: Decimal | None = None,
    ) -> list[ProductSummary]:
        """Group sales by case-sensitive product name, compute totals, and sort alphabetically.

        Exact line revenues (`Decimal(quantity) * unit_price`) are summed per product first,
        then `total_revenue` is rounded once per product to 2 decimal places using `ROUND_HALF_UP`.
        When `min_revenue` is provided, only products with `total_revenue >= min_revenue` are returned.
        """
        threshold = validate_min_revenue(min_revenue)

        quantities: dict[str, int] = defaultdict(int)
        revenues: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))

        for record in records:
            quantities[record.product] += record.quantity
            revenues[record.product] += Decimal(record.quantity) * record.unit_price

        summaries: list[ProductSummary] = []
        for product in sorted(quantities):
            rounded_revenue = revenues[product].quantize(
                _TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP
            )
            if threshold is not None and rounded_revenue < threshold:
                continue
            summaries.append(
                ProductSummary(
                    product=product,
                    total_quantity=quantities[product],
                    total_revenue=rounded_revenue,
                )
            )
        return summaries

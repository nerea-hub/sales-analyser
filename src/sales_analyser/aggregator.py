"""Pure domain aggregation logic for validated sales records."""

from collections import defaultdict
from collections.abc import Sequence
from decimal import Decimal, ROUND_HALF_UP

from sales_analyser.models import ProductSummary, SaleRecord

_TWO_DECIMAL_PLACES = Decimal("0.01")


class SalesAggregator:
    """Aggregates validated SaleRecord objects by product with exact Decimal arithmetic."""

    def aggregate(self, records: Sequence[SaleRecord]) -> list[ProductSummary]:
        """Group sales by case-sensitive product name, compute totals, and sort alphabetically.

        Exact line revenues (`Decimal(quantity) * unit_price`) are summed per product first,
        then `total_revenue` is rounded once per product to 2 decimal places using `ROUND_HALF_UP`.
        """
        quantities: dict[str, int] = defaultdict(int)
        revenues: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))

        for record in records:
            quantities[record.product] += record.quantity
            revenues[record.product] += Decimal(record.quantity) * record.unit_price

        return [
            ProductSummary(
                product=product,
                total_quantity=quantities[product],
                total_revenue=revenues[product].quantize(
                    _TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP
                ),
            )
            for product in sorted(quantities)
        ]

"""Unit tests for SalesAggregator."""

from decimal import Decimal
import pytest

from sales_analyser.aggregator import SalesAggregator
from sales_analyser.models import InvalidOptionError, ProductSummary, SaleRecord


def test_aggregator_groups_sorts_alphabetically_and_is_case_sensitive() -> None:
    records = [
        SaleRecord(product="Mouse", quantity=5, unit_price=Decimal("20.50")),
        SaleRecord(product="Laptop", quantity=2, unit_price=Decimal("800.00")),
        SaleRecord(product="laptop", quantity=1, unit_price=Decimal("500.00")),
        SaleRecord(product="Laptop", quantity=1, unit_price=Decimal("800.00")),
    ]

    summaries = SalesAggregator().aggregate(records)

    assert summaries == [
        ProductSummary(product="Laptop", total_quantity=3, total_revenue=Decimal("2400.00")),
        ProductSummary(product="Mouse", total_quantity=5, total_revenue=Decimal("102.50")),
        ProductSummary(product="laptop", total_quantity=1, total_revenue=Decimal("500.00")),
    ]


def test_aggregator_sums_exact_decimal_then_rounds_half_up_once() -> None:
    # Two rows of 0.004 sum to 0.008 -> rounds to 0.01 (not 0.00 if rounded per line).
    # One row of 0.025 rounds HALF_UP to 0.03 (not 0.02 as ROUND_HALF_EVEN would give).
    records = [
        SaleRecord(product="Alpha", quantity=1, unit_price=Decimal("0.004")),
        SaleRecord(product="Alpha", quantity=1, unit_price=Decimal("0.004")),
        SaleRecord(product="Beta", quantity=1, unit_price=Decimal("0.025")),
    ]

    summaries = SalesAggregator().aggregate(records)

    assert summaries == [
        ProductSummary(product="Alpha", total_quantity=2, total_revenue=Decimal("0.01")),
        ProductSummary(product="Beta", total_quantity=1, total_revenue=Decimal("0.03")),
    ]


def test_aggregator_handles_empty_input() -> None:
    assert SalesAggregator().aggregate([]) == []


def test_aggregator_filters_by_min_revenue_inclusive_boundary() -> None:
    records = [
        SaleRecord(product="Laptop", quantity=3, unit_price=Decimal("800.00")),
        SaleRecord(product="Mouse", quantity=5, unit_price=Decimal("20.50")),
        SaleRecord(product="Pen", quantity=2, unit_price=Decimal("5.00")),
    ]

    # Exact boundary (102.50) is included; Pen (10.00) is excluded.
    filtered = SalesAggregator().aggregate(records, min_revenue=Decimal("102.50"))
    assert filtered == [
        ProductSummary(product="Laptop", total_quantity=3, total_revenue=Decimal("2400.00")),
        ProductSummary(product="Mouse", total_quantity=5, total_revenue=Decimal("102.50")),
    ]

    # Zero threshold retains all products.
    assert len(SalesAggregator().aggregate(records, min_revenue=Decimal("0"))) == 3

    # Threshold higher than all products returns empty list.
    assert SalesAggregator().aggregate(records, min_revenue=Decimal("5000")) == []


@pytest.mark.parametrize(
    "bad_threshold",
    [Decimal("-0.01"), Decimal("-10"), Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")],
)
def test_aggregator_rejects_invalid_min_revenue(bad_threshold: Decimal) -> None:
    with pytest.raises(InvalidOptionError, match="min_revenue"):
        SalesAggregator().aggregate([], min_revenue=bad_threshold)


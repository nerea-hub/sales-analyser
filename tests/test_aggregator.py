"""Unit tests for SalesAggregator."""

from decimal import Decimal

from sales_analyser.aggregator import SalesAggregator
from sales_analyser.models import ProductSummary, SaleRecord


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

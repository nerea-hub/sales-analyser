"""Unit tests for domain models and RecordValidator."""

from dataclasses import FrozenInstanceError
from decimal import Decimal
import pytest

from sales_analyser.models import (
    AnalysisResult,
    ProductSummary,
    RawRecord,
    SaleRecord,
    ValidationError,
)
from sales_analyser.validator import RecordValidator


def test_models_are_immutable() -> None:
    sale = SaleRecord(product="Widget", quantity=2, unit_price=Decimal("10.00"))
    summary = ProductSummary(product="Widget", total_quantity=2, total_revenue=Decimal("20.00"))
    err = ValidationError(row_number=2, reason="bad value", location_type="line")
    result = AnalysisResult(summaries=(summary,), errors=(err,), valid_count=1)

    with pytest.raises(FrozenInstanceError):
        sale.quantity = 5  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        summary.total_quantity = 5  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        err.reason = "other"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        result.valid_count = 0  # type: ignore[misc]


def test_validation_error_format_message() -> None:
    err = ValidationError(row_number=3, reason="quantity must be greater than 0", location_type="line")
    assert err.format_message() == "Skipped invalid record (line 3): quantity must be greater than 0"


def test_validate_csv_record_valid_and_trims_product() -> None:
    validator = RecordValidator()
    result = validator.validate_record(
        {"product": "  Widget  ", "quantity": "3", "unit_price": "12.50"},
        row_number=2,
        location_type="line",
        strict_types=False,
    )
    assert result == SaleRecord(product="Widget", quantity=3, unit_price=Decimal("12.50"))


def test_validate_json_record_valid_strict_types() -> None:
    validator = RecordValidator()
    result = validator.validate_record(
        {"product": "Laptop", "quantity": 2, "unit_price": 800.5},
        row_number=1,
        location_type="index",
        strict_types=True,
    )
    assert result == SaleRecord(product="Laptop", quantity=2, unit_price=Decimal("800.5"))

    int_price = validator.validate_record(
        {"product": "Mouse", "quantity": 4, "unit_price": 20},
        row_number=2,
        location_type="index",
        strict_types=True,
    )
    assert int_price == SaleRecord(product="Mouse", quantity=4, unit_price=Decimal("20"))


@pytest.mark.parametrize(
    "raw,strict_types,expected_fragment",
    [
        ("not-a-dict", True, "mapping/object"),
        (123, True, "mapping/object"),
        (None, True, "mapping/object"),
        (["Laptop", 1, 10], True, "mapping/object"),
        ({"product": "A", "quantity": "1", "unit_price": "10", None: ["extra"]}, False, "extra column"),
        ({"product": "A", "quantity": "1"}, False, "missing required field"),
        ({"product": "A", "quantity": "1", "unit_price": None}, False, "missing required field"),
        ({"product": "", "quantity": "3", "unit_price": "10.00"}, False, "product"),
        ({"product": "   ", "quantity": "3", "unit_price": "10.00"}, False, "product"),
        ({"product": 123, "quantity": 3, "unit_price": 10.0}, True, "product"),
        ({"product": "A", "quantity": 0, "unit_price": 10.0}, True, "greater than 0"),
        ({"product": "A", "quantity": -1, "unit_price": 10.0}, True, "greater than 0"),
        ({"product": "A", "quantity": "0", "unit_price": "10.00"}, False, "greater than 0"),
        ({"product": "A", "quantity": "-2", "unit_price": "10.00"}, False, "greater than 0"),
        ({"product": "A", "quantity": "2.5", "unit_price": "10.00"}, False, "positive integer"),
        ({"product": "A", "quantity": "1_0", "unit_price": "10.00"}, False, "positive integer"),
        ({"product": "A", "quantity": 2.5, "unit_price": 10.0}, True, "positive integer"),
        ({"product": "A", "quantity": 3.0, "unit_price": 10.0}, True, "positive integer"),
        ({"product": "A", "quantity": "3", "unit_price": 10.0}, True, "positive integer"),
        ({"product": "A", "quantity": True, "unit_price": 10.0}, True, "boolean"),
        ({"product": "A", "quantity": False, "unit_price": 10.0}, False, "boolean"),
        ({"product": "A", "quantity": 2, "unit_price": True}, True, "boolean"),
        ({"product": "A", "quantity": 2, "unit_price": False}, False, "boolean"),
        ({"product": "A", "quantity": 2, "unit_price": "12.50"}, True, "positive number"),
        ({"product": "A", "quantity": "2", "unit_price": "abc"}, False, "positive number"),
        ({"product": "A", "quantity": "2", "unit_price": "0"}, False, "greater than 0"),
        ({"product": "A", "quantity": "2", "unit_price": "-5.00"}, False, "greater than 0"),
        ({"product": "A", "quantity": 2, "unit_price": 0}, True, "greater than 0"),
        ({"product": "A", "quantity": 2, "unit_price": -1.5}, True, "greater than 0"),
        ({"product": "A", "quantity": 2, "unit_price": float("nan")}, True, "finite"),
        ({"product": "A", "quantity": 2, "unit_price": float("inf")}, True, "finite"),
        ({"product": "A", "quantity": 2, "unit_price": float("-inf")}, True, "finite"),
        ({"product": "A", "quantity": "2", "unit_price": "NaN"}, False, "finite"),
        ({"product": "A", "quantity": "2", "unit_price": "Infinity"}, False, "finite"),
        ({"product": "A", "quantity": "2", "unit_price": "-Infinity"}, False, "finite"),
    ],
)
def test_validate_record_rejects_invalid_inputs(
    raw: object, strict_types: bool, expected_fragment: str
) -> None:
    validator = RecordValidator()
    result = validator.validate_record(
        raw, row_number=4, location_type="line", strict_types=strict_types
    )
    assert isinstance(result, ValidationError)
    assert result.row_number == 4
    assert expected_fragment in result.reason


def test_validate_all_splits_valid_and_invalid_records() -> None:
    validator = RecordValidator()
    raw_records = [
        RawRecord(2, {"product": "Keyboard", "quantity": "2", "unit_price": "50.00"}, "line", False),
        RawRecord(3, {"product": "Keyboard", "quantity": "-1", "unit_price": "50.00"}, "line", False),
        RawRecord(4, {"product": "", "quantity": "3", "unit_price": "10.00"}, "line", False),
    ]

    valid, errors = validator.validate_all(raw_records)

    assert valid == [SaleRecord(product="Keyboard", quantity=2, unit_price=Decimal("50.00"))]
    assert len(errors) == 2
    assert [e.row_number for e in errors] == [3, 4]
    assert all(e.location_type == "line" for e in errors)

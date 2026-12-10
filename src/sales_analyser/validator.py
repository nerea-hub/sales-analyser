"""Validation logic converting raw records into validated SaleRecord objects."""

from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
import math
import re

from sales_analyser.models import RawRecord, SaleRecord, ValidationError

REQUIRED_FIELDS: frozenset[str] = frozenset({"product", "quantity", "unit_price"})
_STRICT_INT_PATTERN = re.compile(r"^[+-]?\d+$")


class RecordValidator:
    """Validates raw sales records into SaleRecord instances or ValidationError entries."""

    def validate_record(
        self,
        raw: object,
        row_number: int,
        *,
        location_type: str = "row",
        strict_types: bool = False,
    ) -> SaleRecord | ValidationError:
        """Validate a single raw record.

        Args:
            raw: Unvalidated record payload (expected to be a dict).
            row_number: 1-based line number (CSV) or item index (JSON).
            location_type: Label used in error messages ("line", "index", or "row").
            strict_types: When True (JSON), enforce native JSON numeric types
                (`int` for quantity; `int | float` for unit_price). When False (CSV),
                parse numeric strings strictly.
        """
        if not isinstance(raw, dict):
            return ValidationError(
                row_number=row_number,
                reason="record must be a JSON object",
                location_type=location_type,
            )

        if None in raw:
            return ValidationError(
                row_number=row_number,
                reason="malformed row with unexpected extra column(s)",
                location_type=location_type,
            )

        missing = sorted(
            field for field in REQUIRED_FIELDS if field not in raw or raw[field] is None
        )
        if missing:
            return ValidationError(
                row_number=row_number,
                reason=f"missing required field(s): {', '.join(missing)}",
                location_type=location_type,
            )

        product, product_err = self._parse_product(raw["product"])
        if product_err is not None:
            return ValidationError(
                row_number=row_number,
                reason=product_err,
                location_type=location_type,
            )

        quantity, qty_err = self._parse_quantity(raw["quantity"], strict_types=strict_types)
        if qty_err is not None:
            return ValidationError(
                row_number=row_number,
                reason=qty_err,
                location_type=location_type,
            )

        unit_price, price_err = self._parse_unit_price(
            raw["unit_price"], strict_types=strict_types
        )
        if price_err is not None:
            return ValidationError(
                row_number=row_number,
                reason=price_err,
                location_type=location_type,
            )

        assert product is not None
        assert quantity is not None
        assert unit_price is not None
        return SaleRecord(product=product, quantity=quantity, unit_price=unit_price)

    def validate_all(
        self, records: Sequence[RawRecord]
    ) -> tuple[list[SaleRecord], list[ValidationError]]:
        """Validate a sequence of RawRecord entries, separating valid records and errors."""
        valid_records: list[SaleRecord] = []
        errors: list[ValidationError] = []

        for item in records:
            result = self.validate_record(
                item.data,
                item.row_number,
                location_type=item.location_type,
                strict_types=item.strict_types,
            )
            if isinstance(result, SaleRecord):
                valid_records.append(result)
            else:
                errors.append(result)

        return valid_records, errors

    @staticmethod
    def _parse_product(value: object) -> tuple[str | None, str | None]:
        if not isinstance(value, str):
            return None, "product must be a non-empty string"
        trimmed = value.strip()
        if not trimmed:
            return None, "product must be a non-empty string"
        return trimmed, None

    @staticmethod
    def _parse_quantity(
        value: object, *, strict_types: bool
    ) -> tuple[int | None, str | None]:
        if isinstance(value, bool):
            return None, "quantity must be a positive integer (boolean not allowed)"

        quantity: int
        if strict_types:
            if not isinstance(value, int):
                return None, "quantity must be a positive integer"
            quantity = value
        else:
            if isinstance(value, int):
                quantity = value
            elif isinstance(value, str):
                stripped = value.strip()
                if not _STRICT_INT_PATTERN.match(stripped):
                    return None, "quantity must be a positive integer"
                quantity = int(stripped)
            else:
                return None, "quantity must be a positive integer"

        if quantity <= 0:
            return None, "quantity must be greater than 0"
        return quantity, None

    @staticmethod
    def _parse_unit_price(
        value: object, *, strict_types: bool
    ) -> tuple[Decimal | None, str | None]:
        if isinstance(value, bool):
            return None, "unit_price must be a positive number (boolean not allowed)"

        price: Decimal
        if strict_types:
            if isinstance(value, int):
                price = Decimal(value)
            elif isinstance(value, float):
                if not math.isfinite(value):
                    return None, "unit_price must be a finite positive number"
                price = Decimal(str(value))
            else:
                return None, "unit_price must be a positive number"
        else:
            if isinstance(value, Decimal):
                price = value
            elif isinstance(value, int):
                price = Decimal(value)
            elif isinstance(value, float):
                if not math.isfinite(value):
                    return None, "unit_price must be a finite positive number"
                price = Decimal(str(value))
            elif isinstance(value, str):
                stripped = value.strip()
                if not stripped or "_" in stripped:
                    return None, "unit_price must be a positive number"
                try:
                    price = Decimal(stripped)
                except InvalidOperation:
                    return None, "unit_price must be a positive number"
            else:
                return None, "unit_price must be a positive number"

        if not price.is_finite():
            return None, "unit_price must be a finite positive number"
        if price <= Decimal("0"):
            return None, "unit_price must be greater than 0"
        return price, None

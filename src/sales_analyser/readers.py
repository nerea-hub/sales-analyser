"""Input readers implementing the SalesReader strategy interface."""

import csv
import io
import json
from pathlib import Path
from typing import Protocol

from sales_analyser.models import InputReadError, RawRecord
from sales_analyser.validator import REQUIRED_FIELDS


class SalesReader(Protocol):
    """Strategy interface for reading raw sales records from a file."""

    def read(self, path: Path) -> list[RawRecord]:
        """Read and return raw records from the given file path."""
        ...


def _read_non_empty_text(path: Path) -> str:
    """Validate that `path` exists, is readable UTF-8 text, and is not empty."""
    if not path.exists():
        raise InputReadError(f"Input file not found: {path}")
    if not path.is_file():
        raise InputReadError(f"Input path is not a regular file: {path}")

    try:
        content = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputReadError(f"Unable to read input file '{path}': {exc}") from exc

    if not content.strip():
        raise InputReadError(f"Input file is empty: {path}")

    return content


class CsvSalesReader:
    """Reads sales records from UTF-8 (with optional BOM) CSV files."""

    def read(self, path: Path) -> list[RawRecord]:
        content = _read_non_empty_text(path)
        stream = io.StringIO(content, newline="")

        try:
            reader = csv.DictReader(stream)
            fieldnames = reader.fieldnames
            if not fieldnames:
                raise InputReadError(f"CSV file has no header row: {path}")

            missing_columns = sorted(REQUIRED_FIELDS - set(fieldnames))
            if missing_columns:
                raise InputReadError(
                    f"CSV file '{path}' is missing required column(s): "
                    f"{', '.join(missing_columns)}"
                )

            records: list[RawRecord] = []
            for row in reader:
                records.append(
                    RawRecord(
                        row_number=reader.line_num,
                        data=dict(row),
                        location_type="line",
                        strict_types=False,
                    )
                )
            return records
        except csv.Error as exc:
            raise InputReadError(f"Malformed CSV file '{path}': {exc}") from exc


class JsonSalesReader:
    """Reads sales records from JSON files containing a top-level array."""

    def read(self, path: Path) -> list[RawRecord]:
        content = _read_non_empty_text(path)

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise InputReadError(f"Malformed JSON file '{path}': {exc}") from exc

        if not isinstance(parsed, list):
            raise InputReadError(
                f"Malformed JSON file '{path}': root element must be a JSON array"
            )

        return [
            RawRecord(
                row_number=index,
                data=item,
                location_type="index",
                strict_types=True,
            )
            for index, item in enumerate(parsed, start=1)
        ]

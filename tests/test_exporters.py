"""Unit tests for CsvSummaryExporter and JsonSummaryExporter."""

from decimal import Decimal
import json
from pathlib import Path
import pytest

from sales_analyser.exporters import CsvSummaryExporter, JsonSummaryExporter
from sales_analyser.models import ExportError, ProductSummary


def test_csv_exporter_writes_exact_format_and_creates_parent_dirs(tmp_path: Path) -> None:
    output_file = tmp_path / "nested" / "dir" / "summary.csv"
    summaries = [
        ProductSummary(product="Keyboard", total_quantity=2, total_revenue=Decimal("100.00")),
        ProductSummary(product="Mouse", total_quantity=5, total_revenue=Decimal("102.50")),
    ]

    CsvSummaryExporter().export(summaries, output_file)

    assert output_file.read_text(encoding="utf-8").splitlines() == [
        "product,total_quantity,total_revenue",
        "Keyboard,2,100.00",
        "Mouse,5,102.50",
    ]


def test_csv_exporter_writes_header_only_for_empty_summaries(tmp_path: Path) -> None:
    output_file = tmp_path / "empty.csv"

    CsvSummaryExporter().export([], output_file)

    assert output_file.read_text(encoding="utf-8").splitlines() == [
        "product,total_quantity,total_revenue"
    ]


def test_json_exporter_writes_exact_float_revenue_format(tmp_path: Path) -> None:
    output_file = tmp_path / "nested" / "summary.json"
    summaries = [
        ProductSummary(product="Laptop", total_quantity=3, total_revenue=Decimal("2400.00")),
        ProductSummary(product="Mouse", total_quantity=5, total_revenue=Decimal("102.50")),
    ]

    JsonSummaryExporter().export(summaries, output_file)

    parsed = json.loads(output_file.read_text(encoding="utf-8"))
    assert parsed == [
        {"product": "Laptop", "total_quantity": 3, "total_revenue": 2400.0},
        {"product": "Mouse", "total_quantity": 5, "total_revenue": 102.5},
    ]
    assert isinstance(parsed[0]["total_revenue"], float)


def test_json_exporter_writes_empty_array_for_empty_summaries(tmp_path: Path) -> None:
    output_file = tmp_path / "empty.json"

    JsonSummaryExporter().export([], output_file)

    assert json.loads(output_file.read_text(encoding="utf-8")) == []


def test_exporters_raise_export_error_when_target_is_directory(tmp_path: Path) -> None:
    with pytest.raises(ExportError, match="directory"):
        CsvSummaryExporter().export([], tmp_path)

    with pytest.raises(ExportError, match="directory"):
        JsonSummaryExporter().export([], tmp_path)

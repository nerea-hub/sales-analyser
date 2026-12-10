"""Unit tests for CsvSalesReader and JsonSalesReader."""

from pathlib import Path
import pytest

from sales_analyser.models import InputReadError
from sales_analyser.readers import CsvSalesReader, JsonSalesReader


def test_csv_reader_reads_valid_file_with_line_numbers(tmp_path: Path) -> None:
    csv_file = tmp_path / "sales.csv"
    csv_file.write_text(
        "product,quantity,unit_price\nLaptop,2,800.00\nMouse,5,20.50\n",
        encoding="utf-8",
    )

    records = CsvSalesReader().read(csv_file)

    assert len(records) == 2
    assert records[0].row_number == 2
    assert records[0].location_type == "line"
    assert records[0].strict_types is False
    assert records[0].data == {"product": "Laptop", "quantity": "2", "unit_price": "800.00"}
    assert records[1].row_number == 3


def test_csv_reader_handles_utf8_bom(tmp_path: Path) -> None:
    csv_file = tmp_path / "bom.csv"
    csv_file.write_text(
        "product,quantity,unit_price\nWidget,1,9.99\n",
        encoding="utf-8-sig",
    )

    records = CsvSalesReader().read(csv_file)
    assert len(records) == 1
    assert records[0].data == {"product": "Widget", "quantity": "1", "unit_price": "9.99"}


def test_csv_reader_header_only_returns_empty_list(tmp_path: Path) -> None:
    csv_file = tmp_path / "header_only.csv"
    csv_file.write_text("product,quantity,unit_price\n", encoding="utf-8")

    assert CsvSalesReader().read(csv_file) == []


def test_csv_reader_preserves_extra_column_key_for_validator(tmp_path: Path) -> None:
    csv_file = tmp_path / "extra.csv"
    csv_file.write_text(
        "product,quantity,unit_price\nWidget,1,9.99,EXTRA\n",
        encoding="utf-8",
    )

    records = CsvSalesReader().read(csv_file)
    assert len(records) == 1
    assert isinstance(records[0].data, dict)
    assert None in records[0].data


def test_csv_reader_rejects_missing_required_columns(tmp_path: Path) -> None:
    csv_file = tmp_path / "bad_header.csv"
    csv_file.write_text("product,qty,price\nWidget,1,9.99\n", encoding="utf-8")

    with pytest.raises(InputReadError, match="missing required column"):
        CsvSalesReader().read(csv_file)


@pytest.mark.parametrize("content", ["", "   \n\t\n"])
def test_csv_reader_rejects_empty_or_whitespace_file(tmp_path: Path, content: str) -> None:
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text(content, encoding="utf-8")

    with pytest.raises(InputReadError, match="empty"):
        CsvSalesReader().read(csv_file)


def test_csv_reader_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InputReadError, match="not found"):
        CsvSalesReader().read(tmp_path / "missing.csv")


def test_json_reader_reads_valid_array_and_non_object_items(tmp_path: Path) -> None:
    json_file = tmp_path / "sales.json"
    json_file.write_text(
        '[{"product": "Laptop", "quantity": 2, "unit_price": 800.0}, "bad-item"]',
        encoding="utf-8",
    )

    records = JsonSalesReader().read(json_file)

    assert len(records) == 2
    assert records[0].row_number == 1
    assert records[0].location_type == "index"
    assert records[0].strict_types is True
    assert records[0].data == {"product": "Laptop", "quantity": 2, "unit_price": 800.0}
    assert records[1].row_number == 2
    assert records[1].data == "bad-item"


def test_json_reader_empty_array_returns_empty_list(tmp_path: Path) -> None:
    json_file = tmp_path / "empty_list.json"
    json_file.write_text("[]", encoding="utf-8")

    assert JsonSalesReader().read(json_file) == []


def test_json_reader_rejects_malformed_json(tmp_path: Path) -> None:
    json_file = tmp_path / "broken.json"
    json_file.write_text('[{"product": "Laptop"', encoding="utf-8")

    with pytest.raises(InputReadError, match="Malformed JSON"):
        JsonSalesReader().read(json_file)


@pytest.mark.parametrize("content", ['{"product": "Laptop"}', '"hello"', "42"])
def test_json_reader_rejects_non_list_root(tmp_path: Path, content: str) -> None:
    json_file = tmp_path / "non_list.json"
    json_file.write_text(content, encoding="utf-8")

    with pytest.raises(InputReadError, match="JSON array"):
        JsonSalesReader().read(json_file)


@pytest.mark.parametrize("content", ["", "   \n"])
def test_json_reader_rejects_empty_file(tmp_path: Path, content: str) -> None:
    json_file = tmp_path / "empty.json"
    json_file.write_text(content, encoding="utf-8")

    with pytest.raises(InputReadError, match="empty"):
        JsonSalesReader().read(json_file)


def test_json_reader_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InputReadError, match="not found"):
        JsonSalesReader().read(tmp_path / "missing.json")

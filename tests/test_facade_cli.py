"""Integration and facade tests covering Acceptance Examples A, B, C, and edge cases."""

from collections.abc import Sequence
from decimal import Decimal
import io
import json
from pathlib import Path
import subprocess
import sys
import pytest

from sales_analyser.cli import main
from sales_analyser.facade import SalesAnalyserFacade
from sales_analyser.models import ProductSummary, RawRecord


def test_acceptance_example_a_valid_csv_to_json(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.csv"
    output_file = tmp_path / "summary.json"
    input_file.write_text(
        "product,quantity,unit_price\n"
        "Laptop,2,800.00\n"
        "Mouse,5,20.50\n"
        "Laptop,1,800.00\n",
        encoding="utf-8",
    )

    stderr = io.StringIO()
    exit_code = main(
        ["--input", str(input_file), "--output", str(output_file)],
        err_stream=stderr,
    )

    assert exit_code == 0
    assert stderr.getvalue() == ""
    assert json.loads(output_file.read_text(encoding="utf-8")) == [
        {"product": "Laptop", "total_quantity": 3, "total_revenue": 2400.0},
        {"product": "Mouse", "total_quantity": 5, "total_revenue": 102.5},
    ]


def test_acceptance_example_b_mixed_valid_and_invalid_csv_to_csv(tmp_path: Path) -> None:
    input_file = tmp_path / "mixed.csv"
    output_file = tmp_path / "summary.csv"
    input_file.write_text(
        "product,quantity,unit_price\n"
        "Keyboard,2,50.00\n"
        "Keyboard,-1,50.00\n"
        ",3,10.00\n"
        "Mouse,4,abc\n",
        encoding="utf-8",
    )

    stderr = io.StringIO()
    exit_code = main(
        ["--input", str(input_file), "--output", str(output_file)],
        err_stream=stderr,
    )

    assert exit_code == 0
    err_lines = stderr.getvalue().strip().splitlines()
    assert len(err_lines) == 3
    assert "line 3" in err_lines[0]
    assert "line 4" in err_lines[1]
    assert "line 5" in err_lines[2]
    assert output_file.read_text(encoding="utf-8").splitlines() == [
        "product,total_quantity,total_revenue",
        "Keyboard,2,100.00",
    ]


def test_acceptance_example_c_unsupported_input_format_creates_no_output(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.xml"
    output_file = tmp_path / "out" / "summary.json"
    input_file.write_text("<sales></sales>", encoding="utf-8")

    stderr = io.StringIO()
    exit_code = main(
        ["--input", str(input_file), "--output", str(output_file)],
        err_stream=stderr,
    )

    assert exit_code != 0
    assert "unsupported input format" in stderr.getvalue().lower()
    assert not output_file.exists()
    assert not output_file.parent.exists()


def test_json_to_csv_with_mixed_valid_and_invalid_records(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.json"
    output_file = tmp_path / "summary.csv"
    input_file.write_text(
        json.dumps(
            [
                {"product": "  Pen ", "quantity": 3, "unit_price": 1.5},
                "not-an-object",
                {"product": "Pen", "quantity": True, "unit_price": 1.5},
                {"product": "Pen", "quantity": "2", "unit_price": 1.5},
                {"product": "Book", "quantity": 1, "unit_price": "9.99"},
                {"product": "Pen", "quantity": 2, "unit_price": 1.5},
            ]
        ),
        encoding="utf-8",
    )

    stderr = io.StringIO()
    exit_code = main(
        ["--input", str(input_file), "--output", str(output_file)],
        err_stream=stderr,
    )

    assert exit_code == 0
    err_lines = stderr.getvalue().strip().splitlines()
    assert len(err_lines) == 4
    assert "index 2" in err_lines[0]
    assert "index 3" in err_lines[1]
    assert "index 4" in err_lines[2]
    assert "index 5" in err_lines[3]
    assert output_file.read_text(encoding="utf-8").splitlines() == [
        "product,total_quantity,total_revenue",
        "Pen,5,7.50",
    ]


def test_format_flag_overrides_output_extension_case_insensitively(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.csv"
    output_file = tmp_path / "report.txt"
    input_file.write_text("product,quantity,unit_price\nWidget,2,5.00\n", encoding="utf-8")

    stderr = io.StringIO()
    exit_code = main(
        ["--input", str(input_file), "--output", str(output_file), "--format", "JSON"],
        err_stream=stderr,
    )

    assert exit_code == 0
    assert json.loads(output_file.read_text(encoding="utf-8")) == [
        {"product": "Widget", "total_quantity": 2, "total_revenue": 10.0}
    ]


def test_unsupported_output_extension_without_override_fails_without_creating_file(
    tmp_path: Path,
) -> None:
    input_file = tmp_path / "sales.csv"
    output_file = tmp_path / "report.txt"
    input_file.write_text("product,quantity,unit_price\nWidget,2,5.00\n", encoding="utf-8")

    stderr = io.StringIO()
    exit_code = main(
        ["--input", str(input_file), "--output", str(output_file)],
        err_stream=stderr,
    )

    assert exit_code != 0
    assert "unsupported output format" in stderr.getvalue().lower()
    assert not output_file.exists()


def test_empty_file_fails_with_nonzero_exit_and_no_output_file(tmp_path: Path) -> None:
    input_file = tmp_path / "empty.csv"
    output_file = tmp_path / "sub" / "summary.csv"
    input_file.write_text("   \n", encoding="utf-8")

    stderr = io.StringIO()
    exit_code = main(
        ["--input", str(input_file), "--output", str(output_file)],
        err_stream=stderr,
    )

    assert exit_code != 0
    assert "empty" in stderr.getvalue().lower()
    assert not output_file.exists()
    assert not output_file.parent.exists()


def test_header_only_csv_and_empty_json_array_and_all_invalid_exit_zero(
    tmp_path: Path,
) -> None:
    # Header-only CSV -> CSV
    csv_in = tmp_path / "header_only.csv"
    csv_out = tmp_path / "header_out.csv"
    csv_in.write_text("product,quantity,unit_price\n", encoding="utf-8")
    assert main(["--input", str(csv_in), "--output", str(csv_out)], err_stream=io.StringIO()) == 0
    assert csv_out.read_text(encoding="utf-8").splitlines() == [
        "product,total_quantity,total_revenue"
    ]

    # Empty JSON [] -> JSON
    json_in = tmp_path / "empty_list.json"
    json_out = tmp_path / "empty_out.json"
    json_in.write_text("[]", encoding="utf-8")
    assert main(["--input", str(json_in), "--output", str(json_out)], err_stream=io.StringIO()) == 0
    assert json.loads(json_out.read_text(encoding="utf-8")) == []

    # All invalid rows -> exit 0, stderr populated, empty summary written
    bad_csv = tmp_path / "all_bad.csv"
    bad_out = tmp_path / "all_bad_out.json"
    bad_csv.write_text("product,quantity,unit_price\n,1,10.00\nItem,-5,10.00\n", encoding="utf-8")
    stderr = io.StringIO()
    assert main(["--input", str(bad_csv), "--output", str(bad_out)], err_stream=stderr) == 0
    assert len(stderr.getvalue().strip().splitlines()) == 2
    assert json.loads(bad_out.read_text(encoding="utf-8")) == []


def test_facade_supports_injected_custom_strategies_for_ocp_and_dip(tmp_path: Path) -> None:
    class FakeTsvReader:
        def read(self, path: Path) -> list[RawRecord]:
            return [
                RawRecord(
                    row_number=1,
                    data={"product": "Gadget", "quantity": "2", "unit_price": "15.25"},
                    location_type="line",
                    strict_types=False,
                )
            ]

    exported: list[ProductSummary] = []

    class FakeCollectorExporter:
        def export(self, summaries: Sequence[ProductSummary], output_path: Path) -> None:
            exported.extend(summaries)

    facade = SalesAnalyserFacade(
        readers={"tsv": FakeTsvReader()},
        exporters={"mem": FakeCollectorExporter()},
    )
    result = facade.analyse(tmp_path / "in.tsv", tmp_path / "out.mem")

    assert result.valid_count == 1
    assert result.errors == ()
    assert exported == [
        ProductSummary(product="Gadget", total_quantity=2, total_revenue=Decimal("30.50"))
    ]


def test_module_cli_invocation_subprocess(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.csv"
    output_file = tmp_path / "summary.json"
    input_file.write_text(
        "product,quantity,unit_price\nLaptop,2,800.00\n",
        encoding="utf-8",
    )

    proc = subprocess.run(
        [sys.executable, "-m", "sales_analyser", "--input", str(input_file), "--output", str(output_file)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0
    assert proc.stderr == ""
    assert json.loads(output_file.read_text(encoding="utf-8")) == [
        {"product": "Laptop", "total_quantity": 2, "total_revenue": 1600.0}
    ]


def test_acceptance_example_d_min_revenue_filter_csv_to_json(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.csv"
    output_file = tmp_path / "summary.json"
    input_file.write_text(
        "product,quantity,unit_price\n"
        "Laptop,2,800.00\n"
        "Mouse,5,20.50\n"
        "Laptop,1,800.00\n",
        encoding="utf-8",
    )

    stderr = io.StringIO()
    exit_code = main(
        [
            "--input",
            str(input_file),
            "--output",
            str(output_file),
            "--min-revenue",
            "500",
        ],
        err_stream=stderr,
    )

    assert exit_code == 0
    assert stderr.getvalue() == ""
    assert json.loads(output_file.read_text(encoding="utf-8")) == [
        {"product": "Laptop", "total_quantity": 3, "total_revenue": 2400.0}
    ]


def test_min_revenue_zero_and_all_filtered_out_behavior(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.csv"
    input_file.write_text(
        "product,quantity,unit_price\n"
        "Mouse,5,20.50\n",
        encoding="utf-8",
    )

    # Zero keeps all products
    out_zero = tmp_path / "zero.csv"
    assert (
        main(
            ["--input", str(input_file), "--output", str(out_zero), "--min-revenue", "0"],
            err_stream=io.StringIO(),
        )
        == 0
    )
    assert out_zero.read_text(encoding="utf-8").splitlines() == [
        "product,total_quantity,total_revenue",
        "Mouse,5,102.50",
    ]

    # High threshold writes empty summary cleanly
    out_high = tmp_path / "high.json"
    assert (
        main(
            ["--input", str(input_file), "--output", str(out_high), "--min-revenue", "999.99"],
            err_stream=io.StringIO(),
        )
        == 0
    )
    assert json.loads(out_high.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(
    "bad_value",
    ["-10", "-0.01", "abc", "", "   ", "NaN", "Infinity", "-Infinity", "1_000"],
)
def test_invalid_min_revenue_fails_without_creating_output_file(
    tmp_path: Path, bad_value: str
) -> None:
    input_file = tmp_path / "sales.csv"
    output_file = tmp_path / "never_created" / "summary.json"
    input_file.write_text("product,quantity,unit_price\nLaptop,2,800.00\n", encoding="utf-8")

    stderr = io.StringIO()
    exit_code = main(
        [
            "--input",
            str(input_file),
            "--output",
            str(output_file),
            f"--min-revenue={bad_value}",
        ],
        err_stream=stderr,
    )

    assert exit_code != 0
    assert "min-revenue" in stderr.getvalue().lower()
    assert not output_file.exists()
    assert not output_file.parent.exists()


def test_min_revenue_negative_argument_subprocess(tmp_path: Path) -> None:
    input_file = tmp_path / "sales.csv"
    output_file = tmp_path / "summary.json"
    input_file.write_text("product,quantity,unit_price\nLaptop,2,800.00\n", encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "sales_analyser",
            "--input",
            str(input_file),
            "--output",
            str(output_file),
            "--min-revenue",
            "-10",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode != 0
    assert "min-revenue" in proc.stderr.lower()
    assert not output_file.exists()


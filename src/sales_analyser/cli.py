"""Command-line interface for Sales Analyser."""

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys
from typing import TextIO

from sales_analyser.exporters import CsvSummaryExporter, JsonSummaryExporter
from sales_analyser.facade import SalesAnalyserFacade
from sales_analyser.models import SalesAnalyserError
from sales_analyser.readers import CsvSalesReader, JsonSalesReader


def create_default_facade() -> SalesAnalyserFacade:
    """Wire the default CSV and JSON strategies into a SalesAnalyserFacade."""
    return SalesAnalyserFacade(
        readers={
            "csv": CsvSalesReader(),
            "json": JsonSalesReader(),
        },
        exporters={
            "csv": CsvSummaryExporter(),
            "json": JsonSummaryExporter(),
        },
    )


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="python -m sales_analyser",
        description=(
            "Validate raw sales files (CSV or JSON), aggregate product revenue, "
            "and export clean summary reports."
        ),
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Path to the input sales file (.csv or .json).",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Path to the output summary file.",
    )
    parser.add_argument(
        "--format",
        dest="output_format",
        default=None,
        metavar="{csv,json}",
        help="Explicitly set output format (csv or json), overriding --output extension.",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    facade: SalesAnalyserFacade | None = None,
    err_stream: TextIO | None = None,
) -> int:
    """Run the Sales Analyser CLI and return a process exit code."""
    stderr = err_stream if err_stream is not None else sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)

    active_facade = facade if facade is not None else create_default_facade()

    try:
        result = active_facade.analyse(
            input_path=args.input,
            output_path=args.output,
            output_format=args.output_format,
        )
    except SalesAnalyserError as exc:
        print(f"Error: {exc}", file=stderr)
        return 1

    for validation_error in result.errors:
        print(validation_error.format_message(), file=stderr)

    return 0

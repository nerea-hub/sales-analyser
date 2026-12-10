"""Summary exporters implementing the SummaryExporter strategy interface."""

from collections.abc import Sequence
import csv
import json
from pathlib import Path
from typing import Protocol

from sales_analyser.models import ExportError, ProductSummary

CSV_SUMMARY_HEADERS: tuple[str, str, str] = (
    "product",
    "total_quantity",
    "total_revenue",
)


class SummaryExporter(Protocol):
    """Strategy interface for exporting aggregated product summaries."""

    def export(self, summaries: Sequence[ProductSummary], output_path: Path) -> None:
        """Write aggregated summaries to `output_path`."""
        ...


def _prepare_output_path(output_path: Path) -> None:
    """Ensure the destination is not an existing directory and parent dirs exist."""
    if output_path.exists() and output_path.is_dir():
        raise ExportError(f"Output path is a directory: {output_path}")
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ExportError(
            f"Unable to create output directory '{output_path.parent}': {exc}"
        ) from exc


class CsvSummaryExporter:
    """Exports ProductSummary rows to a CSV file with 2 fixed decimal places for revenue."""

    def export(self, summaries: Sequence[ProductSummary], output_path: Path) -> None:
        _prepare_output_path(output_path)
        try:
            with output_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(CSV_SUMMARY_HEADERS)
                for summary in summaries:
                    writer.writerow(
                        [
                            summary.product,
                            summary.total_quantity,
                            f"{summary.total_revenue:.2f}",
                        ]
                    )
        except OSError as exc:
            raise ExportError(
                f"Unable to write CSV summary to '{output_path}': {exc}"
            ) from exc


class JsonSummaryExporter:
    """Exports ProductSummary rows to a formatted JSON array with float revenue values."""

    def export(self, summaries: Sequence[ProductSummary], output_path: Path) -> None:
        _prepare_output_path(output_path)
        payload = [
            {
                "product": summary.product,
                "total_quantity": summary.total_quantity,
                "total_revenue": float(summary.total_revenue),
            }
            for summary in summaries
        ]
        try:
            with output_path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2)
                handle.write("\n")
        except OSError as exc:
            raise ExportError(
                f"Unable to write JSON summary to '{output_path}': {exc}"
            ) from exc

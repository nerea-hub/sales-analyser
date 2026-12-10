"""Facade coordinating format strategy lookup, reading, validation, aggregation, and export."""

from collections.abc import Mapping
from pathlib import Path

from sales_analyser.aggregator import SalesAggregator
from sales_analyser.exporters import (
    CsvSummaryExporter,
    JsonSummaryExporter,
    SummaryExporter,
)
from sales_analyser.models import AnalysisResult, UnsupportedFormatError
from sales_analyser.readers import CsvSalesReader, JsonSalesReader, SalesReader
from sales_analyser.validator import RecordValidator


def _normalize_format(fmt: str) -> str:
    return fmt.strip().lstrip(".").lower()


class SalesAnalyserFacade:
    """Cohesive pipeline entry point depending only on reader/exporter abstractions."""

    def __init__(
        self,
        readers: Mapping[str, SalesReader],
        exporters: Mapping[str, SummaryExporter],
        validator: RecordValidator | None = None,
        aggregator: SalesAggregator | None = None,
    ) -> None:
        self._readers: dict[str, SalesReader] = {
            _normalize_format(key): reader for key, reader in readers.items()
        }
        self._exporters: dict[str, SummaryExporter] = {
            _normalize_format(key): exporter for key, exporter in exporters.items()
        }
        self._validator = validator if validator is not None else RecordValidator()
        self._aggregator = aggregator if aggregator is not None else SalesAggregator()

    def analyse(
        self,
        input_path: Path,
        output_path: Path,
        output_format: str | None = None,
    ) -> AnalysisResult:
        """Execute the full sales analysis pipeline from input file to exported summary."""
        reader = self._resolve_reader(input_path)
        exporter = self._resolve_exporter(output_path, output_format)

        raw_records = reader.read(input_path)
        valid_records, errors = self._validator.validate_all(raw_records)
        summaries = self._aggregator.aggregate(valid_records)
        exporter.export(summaries, output_path)

        return AnalysisResult(
            summaries=tuple(summaries),
            errors=tuple(errors),
            valid_count=len(valid_records),
        )

    def _resolve_reader(self, input_path: Path) -> SalesReader:
        input_fmt = _normalize_format(input_path.suffix)
        reader = self._readers.get(input_fmt)
        if reader is None:
            supported = ", ".join(sorted(self._readers))
            display = input_path.suffix or "(none)"
            raise UnsupportedFormatError(
                f"Unsupported input format '{display}'. Supported formats: {supported}"
            )
        return reader

    def _resolve_exporter(
        self, output_path: Path, output_format: str | None
    ) -> SummaryExporter:
        raw_fmt = output_format if output_format is not None else output_path.suffix
        resolved_fmt = _normalize_format(raw_fmt)
        exporter = self._exporters.get(resolved_fmt)
        if exporter is None:
            supported = ", ".join(sorted(self._exporters))
            display = raw_fmt or "(none)"
            raise UnsupportedFormatError(
                f"Unsupported output format '{display}'. Supported formats: {supported}"
            )
        return exporter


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

# Sales Analyser — Implementation Plan

## 1. Architecture & Responsibilities
The application uses a clean layered package structure under `src/sales_analyser/`:
- `models.py`: Immutable dataclasses (`SaleRecord`, `ProductSummary`, `ValidationError`, `AnalysisResult`).
- `readers.py`: `SalesReader` interface (Protocol/ABC) and concrete implementations `CsvSalesReader`, `JsonSalesReader`.
- `validator.py`: Validates raw dictionaries into `SaleRecord` instances or collects `ValidationError` entries.
- `aggregator.py`: Pure domain logic grouping valid `SaleRecord` items by product, computing totals using `Decimal`, and optionally filtering by minimum revenue threshold (`min_revenue`).
- `exporters.py`: `SummaryExporter` interface (Protocol/ABC) and concrete implementations `CsvSummaryExporter`, `JsonSummaryExporter`.
- `facade.py`: `SalesAnalyserFacade` coordinating format selection, reading, validation, aggregation/filtering, and export while depending strictly on `SalesReader`/`SummaryExporter` abstractions.
- `cli.py` & `__main__.py`: Parses CLI arguments (`argparse`, including `--min-revenue`), wires `create_default_facade()`, invokes `SalesAnalyserFacade`, prints errors/warnings to `stderr`, and sets exit codes.

## 2. Dependencies
- **Production:** Python 3.12 standard library only (`csv`, `json`, `decimal`, `argparse`, `pathlib`, `dataclasses`, `typing`).
- **Development/Test:** `pytest` (listed in `requirements-dev.txt`).

## 3. SOLID Principles & Design Patterns Justification

### SOLID Principles
- **SRP (Single Responsibility Principle):** File parsing, record validation, revenue aggregation, and report exporting live in separate modules so each changes for a single reason.
- **OCP (Open/Closed Principle):** New formats (e.g., XML or YAML) can be added by implementing `SalesReader` or `SummaryExporter` without modifying aggregation or facade logic.
- **DIP (Dependency Inversion Principle):** `SalesAnalyserFacade` depends on the `SalesReader` and `SummaryExporter` abstractions rather than concrete CSV/JSON classes.

### Pattern 1: Strategy (Behavioral)
- **Problem:** Supporting multiple input and output formats (CSV, JSON) with conditional `if/elif` branches inside the core pipeline couples format parsing/serialization to business logic and violates OCP.
- **Participants:**
  - *Strategy interfaces:* `SalesReader`, `SummaryExporter`.
  - *Concrete strategies:* `CsvSalesReader`, `JsonSalesReader`, `CsvSummaryExporter`, `JsonSummaryExporter`.
  - *Context:* `SalesAnalyserFacade`.
- **Benefit:** Formats are interchangeable, isolated, and independently testable.
- **Simpler Alternative:** Two plain functions `read_file(path)` and `write_file(path, data)` with `if ext == ".csv": ... elif ext == ".json": ...`. Strategy is justified here because both input and output formats vary independently and are core to the domain.

### Pattern 2: Facade (Structural)
- **Problem:** The CLI layer (or any future interface) would otherwise need to wire readers, validators, aggregators, and exporters directly, duplicating orchestration logic.
- **Participants:**
  - *Facade:* `SalesAnalyserFacade` (`analyse(input_path, output_path, output_format, min_revenue)`).
  - *Subsystem classes:* `SalesReader`, `RecordValidator`, `SalesAggregator`, `SummaryExporter`.
- **Benefit:** Exposes a single cohesive entry point and keeps `cli.py` thin.
- **Simpler Alternative:** Putting orchestration directly inside `cli.py`. Facade is justified so orchestration can be tested directly without invoking subprocesses or `argparse`.

### Proportionality & Rejected Patterns
- **Abstract Factory / Singleton:** Explicitly excluded. Abstract Factory would force input and output formats to be paired (e.g., CSV-only family), preventing CSV-to-JSON conversion. Singleton introduces hidden global state unnecessary for a stateless CLI tool.

## 4. Ordered Implementation Steps

| Step | Scope | Linked Requirements | Verification Check |
|------|-------|---------------------|--------------------|
| 1 | Project layout, `models.py`, and `validator.py` | R1, R2 | Unit tests for valid/invalid records pass via `pytest -v`. |
| 2 | `readers.py` (`CsvSalesReader`, `JsonSalesReader`) | R1, R5 | Unit tests for valid, malformed, empty, and missing CSV/JSON files pass. |
| 3 | `aggregator.py` (`SalesAggregator`) | R3 | Unit tests verify grouping, Decimal precision, and alphabetical sorting. |
| 4 | `exporters.py` (`CsvSummaryExporter`, `JsonSummaryExporter`) | R4, R5 | Unit tests verify exact CSV/JSON output formatting and unsupported format errors. |
| 5 | `facade.py`, `cli.py`, and `__main__.py` | R1–R5 | Integration tests verify Acceptance Examples A, B, and C end-to-end. |
| 6 | `Dockerfile`, `.dockerignore`, and `README.md` | R6 | `docker build`, `docker run` with mounted volume, and `pytest -v` inside container succeed; output file persists after container removal. |
| 7 | Minimum revenue filter (`--min-revenue`) across `aggregator.py`, `facade.py`, `cli.py`, docs, and tests | R7 | Unit and CLI tests verify boundary/filtering behavior, invalid threshold errors without file creation, and Acceptance Example D locally and inside Docker. |

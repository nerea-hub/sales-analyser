# Sales Analyser

A Python 3.12 CLI tool (standard library only in production) that validates raw sales datasets (CSV or JSON), aggregates revenue per product using exact `Decimal` arithmetic, and exports summary reports in CSV or JSON.

## Architecture

Layered package layout under `src/sales_analyser/`:

- `models.py` — Immutable dataclasses (`SaleRecord`, `ProductSummary`, `ValidationError`, `RawRecord`, `AnalysisResult`) and domain exceptions.
- `readers.py` — `SalesReader` strategy protocol with `CsvSalesReader` and `JsonSalesReader`.
- `validator.py` — `RecordValidator` validating raw records and collecting per-row `ValidationError` diagnostics.
- `aggregator.py` — `SalesAggregator` grouping by case-sensitive trimmed `product`, summing exact `Decimal` line totals, rounding once per product (`ROUND_HALF_UP`, 2 decimal places), and sorting alphabetically.
- `exporters.py` — `SummaryExporter` strategy protocol with `CsvSummaryExporter` and `JsonSummaryExporter`.
- `facade.py` — `SalesAnalyserFacade` (strict DIP/OCP via injected `SalesReader`/`SummaryExporter` abstractions).
- `cli.py` & `__main__.py` — Thin `argparse` CLI wiring `create_default_facade()`, printing warnings/errors to `stderr`, and setting exit codes.

## Local Setup & Usage

```powershell
# Create virtual environment and install package + pytest
python -m venv .venv
.\.venv\Scripts\pip.exe install -e . -r requirements-dev.txt

# Run unit and integration tests
.\.venv\Scripts\pytest.exe -v

# Run CLI (output format inferred from --output extension)
.\.venv\Scripts\python.exe -m sales_analyser --input sales.csv --output summary.json

# Override output format explicitly
.\.venv\Scripts\python.exe -m sales_analyser --input sales.csv --output report.txt --format json

# Filter products by minimum total revenue (>= 500)
.\.venv\Scripts\python.exe -m sales_analyser --input sales.csv --output summary.json --min-revenue 500
```

## Docker Usage & Persistence

### 1. Build Image (Python 3.12)

```powershell
docker build -t sales-analyser .
```

### 2. Run Test Suite Inside Container (Python 3.12)

```powershell
docker run --rm --entrypoint pytest sales-analyser -v
```

### 3. Run CLI with Mounted Host Volume (Output Persistence)

Mount a host directory containing your input file to `/data` inside the container. Because output is written to `/data`, the generated report persists on the host after the container is removed (`--rm`).

**PowerShell:**
```powershell
docker run --rm -v "${PWD}\data:/data" sales-analyser --input /data/sales.csv --output /data/summary.json
```

**Bash / macOS / Linux:**
```bash
docker run --rm -v "$(pwd)/data:/data" sales-analyser --input /data/sales.csv --output /data/summary.json
```

Verify the persisted output on the host after container removal:
```powershell
Get-Content .\data\summary.json
```

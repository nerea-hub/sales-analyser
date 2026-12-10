# Sales Analyser — Requirements Specification

## 1. Intended User
Small business analysts and operations staff who need a reproducible command-line tool to validate raw sales files (CSV or JSON), aggregate product revenue, and export clean summary reports without manual spreadsheet work.

## 2. Interface, Language, and Verification
- **Interface:** Command-Line Interface (CLI) invoked as `python -m sales_analyser --input <path> --output <path> [--format csv|json] [--min-revenue <amount>]`.
- **Language & Runtime:** Python 3.12 (standard library only for production code; `pytest` for testing).
- **Test Command:** `pytest -v`

## 3. Numbered Functional Requirements
- **R1 (Input Reading):** Read sales records from `.csv` and `.json` files. Each record must contain `product` (non-empty string), `quantity` (positive integer > 0), and `unit_price` (positive decimal > 0).
- **R2 (Record Validation):** Validate every record. Reject records with missing fields, blank product names, non-numeric values, zero or negative quantities, or zero or negative unit prices. Log/report skipped invalid rows with their line/index number and reason, and continue processing valid records (or exit with non-zero code if the file itself is unreadable/malformed).
- **R3 (Aggregation):** Group valid sales by `product` (case-sensitive trimmed name). For each product, compute `total_quantity` (integer sum) and `total_revenue` (decimal sum of `quantity * unit_price`, rounded to 2 decimal places using half-up or standard Decimal precision). Sort summary rows alphabetically by `product`.
- **R4 (Summary Export):** Export the aggregated summary to `.csv` or `.json`, inferred from `--output` file extension or explicitly overridden by `--format`.
- **R5 (Error Handling):** Gracefully handle missing input files, malformed CSV/JSON syntax, empty input files, and unsupported file extensions by printing a clear error message to `stderr` and returning a non-zero exit code.
- **R6 (Container Output Persistence):** When executed inside Docker with a mounted host volume (e.g., `/data`), exported summary files must be written to the mounted volume so they persist after the container is removed or replaced.
- **R7 (Minimum Revenue Filter):** Support an optional `--min-revenue <amount>` CLI flag accepting a finite decimal `>= 0`. When provided, filter aggregated product summaries to keep only products with `total_revenue >= min_revenue` before exporting. Negative, non-numeric, or non-finite (`NaN`, `Infinity`) values must print a clear error message to `stderr`, return a non-zero exit code, and create no output file.

## 4. Valid and Invalid Inputs
- **Valid CSV:** Header `product,quantity,unit_price` with valid rows (e.g., `Widget,3,12.50`).
- **Valid JSON:** A JSON array of objects containing keys `product`, `quantity`, and `unit_price`.
- **Invalid Inputs:**
  - Missing file path or unsupported extension (e.g., `.txt`, `.xml`).
  - Malformed JSON (broken syntax or root element is not a list) or CSV missing required columns.
  - Individual records with `quantity <= 0`, `quantity = 2.5` (non-integer), `unit_price <= 0`, empty `product`, or missing keys.

## 5. Acceptance Examples

### Example A — Valid CSV to JSON
**Input (`sales.csv`):**
```csv
product,quantity,unit_price
Laptop,2,800.00
Mouse,5,20.50
Laptop,1,800.00
```

**Expected Output (`summary.json`):**
```json
[
  {"product": "Laptop", "total_quantity": 3, "total_revenue": 2400.0},
  {"product": "Mouse", "total_quantity": 5, "total_revenue": 102.5}
]
```

### Example B — Mixed Valid and Invalid Records (CSV to CSV)
**Input (`mixed.csv`):**
```csv
product,quantity,unit_price
Keyboard,2,50.00
Keyboard,-1,50.00
,3,10.00
Mouse,4,abc
```

**Expected Behavior:** Exit code `0`; `stderr` reports 3 skipped invalid rows with reasons; `summary.csv` contains:
```csv
product,total_quantity,total_revenue
Keyboard,2,100.00
```

### Example C — Unsupported Format
**Input:** `sales.xml`
**Expected Behavior:** Non-zero exit code; clear error message on `stderr` stating unsupported format; no output file created.

### Example D — Minimum Revenue Filter (CSV to JSON)
**Input (`sales.csv`):**
```csv
product,quantity,unit_price
Laptop,2,800.00
Mouse,5,20.50
Laptop,1,800.00
```

**Invocation:** `python -m sales_analyser --input sales.csv --output summary.json --min-revenue 500`

**Expected Output (`summary.json`):**
```json
[
  {"product": "Laptop", "total_quantity": 3, "total_revenue": 2400.0}
]
```

**Invalid Filter Invocation:** `--min-revenue -10` or `--min-revenue abc`
**Expected Behavior:** Non-zero exit code; clear error message on `stderr`; no output file created.

## 6. Persistence
No internal database is required. Persistence applies to input datasets and generated summary reports stored in a host directory mounted into the Docker container.

## 7. Scope Exclusions
- No web UI, REST API, or GUI.
- No currency conversion, tax calculation, or date-range filtering (reserved for future changes).
- No multi-file batch merging in v1.0.

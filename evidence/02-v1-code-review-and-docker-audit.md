# Evidence 02 — v1.0 Implementation, Independent Docker Verification & Human Code Review

## Metadata
- **Date:** 2026-12-10
- **Agent & CLI:** Google Antigravity CLI (`agy` v1.5.28) — Model: `Gemini 4 Neon (High)`
- **Branches Inspected:** `feature/core-domain` (`2d7ce94`), `develop` (`9bfc5f4`), `feature/cli-and-docker` (`5815f17`)

---

## 1. Sandbox / Tool-Permission Observation During Execution
While executing Prompt #2 in `agy` CLI (captured in terminal screenshot):
1. `.\.venv\Scripts\pip.exe install -e . -r requirements-dev.txt` initially failed inside standard sandbox network isolation and succeeded on retry outside isolation.
2. Git write commands (`git commit` / `git checkout -b` / `git merge`) initially failed under standard `.git` write isolation rules (`"Git write operations fail under standard isolation rules..."`) and required unsandboxed tool execution permission.

---

## 2. Independent Human Acceptance & Container Replacement Checks (Outside Agent Tests)

Per Requirement 5 (*"Passing generated tests alone does not establish correctness. Demonstrate data surviving container replacement"*), independent checks were executed directly against the built Docker image (`sales-analyser`, Python `3.12.16`):

```text
=== 1. DOCKER PYTEST CHECK ===
Python 3.12.16
75 passed in 0.37s

=== 2. EXAMPLE A IN NAMED CONTAINER (sa-container-1) ===
Command: docker run --name sa-container-1 -v "<host_dir>:/data" sales-analyser --input /data/sales.csv --output /data/summary.json
ExitCode A: 0
Removed container: docker rm sa-container-1
Persisted summary.json on host after container removal:
[
  {
    "product": "Laptop",
    "total_quantity": 3,
    "total_revenue": 2400.0
  },
  {
    "product": "Mouse",
    "total_quantity": 5,
    "total_revenue": 102.5
  }
]

=== 3. EXAMPLE B IN REPLACEMENT CONTAINER (sa-container-2) ===
Command: docker run --name sa-container-2 -v "<host_dir>:/data" sales-analyser --input /data/mixed.csv --output /data/summary.csv
stderr:
  Skipped invalid record (line 3): quantity must be greater than 0
  Skipped invalid record (line 4): product must be a non-empty string
  Skipped invalid record (line 5): unit_price must be a positive number
ExitCode B: 0
Removed container: docker rm sa-container-2
Persisted summary.csv on host after container removal:
product,total_quantity,total_revenue
Keyboard,2,100.00

=== 4. EXAMPLE C (UNSUPPORTED XML) ===
Command: docker run --rm -v "<host_dir>:/data" sales-analyser --input /data/sales.xml --output /data/out.csv
stderr: Error: Unsupported input format '.xml'. Supported formats: csv, json
ExitCode C: 1
Was out.csv created? False
```

---

## 3. Human Pre-Merge Code & SOLID Review Findings (`develop..feature/cli-and-docker`)

Before approving the merge of `feature/cli-and-docker` into `develop`, manual inspection of `src/sales_analyser/` identified two concrete design weaknesses:

1. **Module-Level DIP Violation in `src/sales_analyser/facade.py` (lines 7–13, 87–98):**
   - Although `SalesAnalyserFacade.__init__` accepts abstract `Mapping[str, SalesReader]` and `Mapping[str, SummaryExporter]`, `facade.py` placed `create_default_facade()` in the same file and directly imported concrete strategies (`CsvSalesReader`, `JsonSalesReader`, `CsvSummaryExporter`, `JsonSummaryExporter`).
   - **Cause:** Prompt #2 requested `create_default_facade()` without specifying that composition-root wiring belongs in `cli.py`.
   - **Required Correction before `v1.0.0` merge:** Move `create_default_facade()` to `cli.py` so `facade.py` depends exclusively on abstractions.

2. **Duplication & Format Coupling in `src/sales_analyser/validator.py` (lines 38, 155–173):**
   - `_parse_unit_price` duplicates `int`/`float` finite checks and `Decimal(str(value))` conversion across `if strict_types:` and `else:` branches.
   - Line 38 hardcodes `"record must be a JSON object"` inside a format-agnostic validator.
   - **Required Correction before `v1.0.0` merge:** Deduplicate `_parse_unit_price` and use a format-neutral validation message (`"record must be a mapping/object"`).

3. **Documented Limitation (Trade-off kept intentionally for Step 6 verification):**
   - `Dockerfile` installs `pytest` (`requirements-dev.txt`) and copies `tests/` into a single image running as default container user so `docker run --rm --entrypoint pytest sales-analyser -v` works directly on the built image. A production-hardened deployment could split `test` and non-root `runtime` stages via multi-stage Docker build.

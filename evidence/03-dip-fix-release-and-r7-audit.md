# Evidence 03 — Pre-Merge DIP Refactor, Release `v1.0.0`, Post-Release Change (R7) & Independent CLI Audit

## Metadata
- **Date:** 2026-12-10
- **Agent & CLI:** Google Antigravity CLI (`agy` v1.5.28) — Model: `Gemini 4 Neon (High)`
- **Key Commits & Tags:**
  - `347d054` (`feature/cli-and-docker`): `refactor: enforce module-level DIP in facade and deduplicate validator`
  - `afc4a8a` (`develop`): `merge: integrate feature/cli-and-docker into develop`
  - `6f855c7` (`main`, tag `v1.0.0`): `release: v1.0.0`
  - `44c7c03` (`feature/min-revenue-filter`): `feat: add R7 minimum revenue filter (--min-revenue) with docs and tests`

---

## 1. Verification of Pre-Merge SOLID Correction (`commit 347d054`)

Inspection of `src/sales_analyser/facade.py` after commit `347d054` confirmed:
- Concrete strategy imports (`CsvSalesReader`, `JsonSalesReader`, `CsvSummaryExporter`, `JsonSummaryExporter`) were completely removed from `facade.py`.
- `create_default_facade()` now resides in `src/sales_analyser/cli.py` (composition root), restoring strict module-level Dependency Inversion Principle (DIP).
- Duplicate `int`/`float` finite parsing in `RecordValidator._parse_unit_price` was removed and non-mapping validation error messages were made format-neutral (`"record must be a mapping/object"`).

```text
commit 347d05425450a2834d958bc8550a1fcad42322e9
 README.md                       |  4 ++--
 src/sales_analyser/cli.py       | 18 ++++++++++++++++-
 src/sales_analyser/facade.py    | 22 ++-------------------
 src/sales_analyser/validator.py | 44 ++++++++++++++++-------------------------
 tests/test_models_validator.py  |  8 ++++----
 5 files changed, 42 insertions(+), 54 deletions(-)
```

---

## 2. Independent Docker Verification of Post-Release Requirement R7 (`--min-revenue`)

Executed directly against rebuilt Docker image (`sales-analyser`, Python `3.12.16`, `93 passed in 0.51s`):

```text
=== EXAMPLE D1: --min-revenue 500 ===
Command: docker run --rm -v "<host_dir>:/data" sales-analyser --input /data/sales.csv --output /data/filtered.json --min-revenue 500
ExitCode D1: 0
Output (filtered.json):
[
  {
    "product": "Laptop",
    "total_quantity": 3,
    "total_revenue": 2400.0
  }
]

=== EXAMPLE D2: --min-revenue -10 ===
Command: docker run --rm -v "<host_dir>:/data" sales-analyser --input /data/sales.csv --output /data/neg.json --min-revenue -10
stderr: Error: Invalid --min-revenue value '-10': must be a finite decimal >= 0
ExitCode D2: 1 | Created neg.json? False

=== EXAMPLE D3: --min-revenue abc ===
Command: docker run --rm -v "<host_dir>:/data" sales-analyser --input /data/sales.csv --output /data/nan.json --min-revenue abc
stderr: Error: Invalid --min-revenue value 'abc': must be a finite decimal >= 0
ExitCode D3: 1 | Created nan.json? False
```

---

## 3. Demonstrated Limitation Found Beyond Generated Tests (`argparse` Flag Heuristic)

Per the rubric warning (*"Passing generated tests alone does not establish correctness"*), manual inspection of `tests/test_facade_cli.py:324-345` revealed how the agent tested invalid `--min-revenue` values:

```python
@pytest.mark.parametrize(
    "bad_value",
    ["-10", "-0.01", "abc", "", "   ", "NaN", "Infinity", "-Infinity", "1_000"],
)
...
    f"--min-revenue={bad_value}",
```

Because the agent passed `f"--min-revenue={bad_value}"` as a single `=` token, `-Infinity` reached `_parse_min_revenue()`. Independent Docker testing with two separate tokens (`--min-revenue -Infinity`) showed:

```text
$ docker run --rm sales-analyser --input /tmp/x.csv --output /tmp/y.json --min-revenue -Infinity
usage: python -m sales_analyser [-h] --input INPUT --output OUTPUT
                                [--format {csv,json}] [--min-revenue AMOUNT]
python -m sales_analyser: error: argument --min-revenue: expected one argument
Exit without =: 2

$ docker run --rm sales-analyser --input /tmp/x.csv --output /tmp/y.json --min-revenue=-Infinity
Error: Invalid --min-revenue value '-Infinity': must be a finite decimal >= 0
Exit with =: 1
```

- **Impact & Assessment:** From the CLI user's perspective, both forms still safely return a non-zero exit code (`2` vs `1`) and create no output file. However, for in-process callers invoking `cli.main(["--input", ..., "--min-revenue", "-Infinity"], err_stream=buf)`, Python's `argparse` raises `SystemExit(2)` directly and writes to `sys.stderr` instead of the injected `err_stream`. This demonstrates why human inspection of generated tests is essential even when 93/93 tests pass.

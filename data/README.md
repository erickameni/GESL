# data/

| Directory / file | Contents | Manuscript reference |
|---|---|---|
| `RQ1/RQ1_second_coder_results.csv` | Both coders' per-scenario codings (24 rows) | Cohen's kappa figure, Section 7.1 |
| `RQ3/RQ3_raw_results.csv`, `RQ3_summary.csv` | Developer-productivity raw (8 rows) and summary data | Table 12, Table 13 |
| `RQ4/RQ4_external_benchmark_results.csv`, `_summary.csv` | The externally constructed 20-fault + 5-control suite's results | Table 14/15 (right-hand column) |
| `RQ4/demo_suite_results.csv` | A small, self-generated 12-fault + 4-control demo corpus (`../evaluation/run_diagnostics.py`) | Not a manuscript table — a runnable illustration of the same methodology |
| `trace/trace_validation_results.csv` | Per-script OpCalls/Exec/Holds/Steps, theory vs. Unity | Table 17 |
| `trace/titration_theoretical_trace.json` | The full, 98-event theoretical trace for titration.gesl (`../evaluation/run_theoretical_trace.py`'s output) | Illustrates the event schema `../unity/TraceLogger.cs` also produces |

## What is not here

`data/raw_benchmark_results.csv` and `data/benchmark_summary.csv` (RQ2,
Table 11) are not committed: `../benchmarks/run_benchmarks.py` produces
them, and we leave that to whoever runs it rather than shipping a
timing measurement tied to one specific machine as if it were portable
ground truth. Likewise, the 30-case author-constructed and 20-case
externally constructed `.gesl` fault files behind
`RQ4_external_benchmark_results.csv` are not in this repository (only
their result data is) — `RQ4/demo_suite_results.csv` is a separate,
smaller corpus we generate from the repository's own example scripts to
demonstrate the same methodology end to end, not a substitute for the
original files.

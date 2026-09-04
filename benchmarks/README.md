# benchmarks/

`run_benchmarks.py` is the RQ2 static-analysis-performance benchmark
(Section 7.2, Table 11): it reuses `../examples/titration.gesl`'s
Materials block and its six parsed OpCalls to synthesise scripts of 8
sizes (10 to 5,000 lines), times `../compiler/gesl_analyzer.py`'s
parse-and-check pipeline on each synthetic script 30 times per size, and
writes `../data/raw_benchmark_results.csv` and
`../data/benchmark_summary.csv`.

## Running it

```bash
python3 run_benchmarks.py
```

Takes under a minute on a typical laptop (the 5,000-line size is the
slowest; parsing plus semantic analysis stays in the low milliseconds
even there, consistent with the linear-time bound Section 6.6 proves).

## On measurement integrity

We call the reference analyser as a direct Python import, not a
subprocess: `gesl_analyzer.py` has no external dependencies, so
importing it removes both process-startup overhead (which would
otherwise dominate the timing at small script sizes) and any need for a
"compiler not found, substitute a plausible-looking latency instead"
fallback path. If the import fails, this script fails with a Python
`ImportError` and a non-zero exit code — we would rather it crash
loudly than silently write fabricated numbers into a CSV that Table 11
cites as measured data.

## Reproducing Table 11 exactly

Table 11's published figures come from a run on the hardware described
in the manuscript's evaluation setup. Re-running this script on
different hardware will reproduce the same linear scaling shape and
low-millisecond magnitude, but not necessarily the exact same
millisecond values row for row — ordinary machine-to-machine variance,
not a defect in either the script or the published table.

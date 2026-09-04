# GESL — Generic Educational Simulation Language

Replication package for:

> Eric Désiré Kameni, Samson Durand Priso Essawe Ndedi, Alain Blaise Kabo
> Mbiada, Freddy Mbarga, Justin Olivie Mgba Abanda. **Design and
> Implementation of GESL: A Statically Typed Domain-Specific Language for
> Interactive Simulation Authoring.** Submitted to the *Journal of
> Computer Languages*.

GESL is a statically typed, external domain-specific language for
authoring interactive simulations without general-purpose programming,
compiled to Unity/C#. This repository is the artefact Section 10
("Reproducibility and Artefact Availability") of the manuscript
describes and cites specific paths from.

## Repository structure

```
GESL/
├── grammar/          GESL.g4 — structural grammar (ANTLR4-verified, compiles clean)
├── compiler/          reference parser + semantic analyser (Python, no dependencies)
├── codegen/            C#/Unity code-generation templates
├── unity/               TraceLogger.cs (Unity-side trace instrumentation)
├── examples/            the four demonstration scripts
├── benchmarks/          RQ2 static-analysis performance benchmark
├── evaluation/           RQ4 diagnostics demo + Theorem 4 trace-validation tooling
├── data/
│   ├── RQ1/               second-coder expressiveness results
│   ├── RQ3/                developer-productivity study results
│   ├── RQ4/                 external benchmark results + a runnable demo corpus
│   └── trace/                Theorem 4 trace-validation results
├── protocols/            5 study protocols (4 executed, 1 not yet executed)
├── tests/                 unit tests (9/9 passing)
├── LICENSE
└── README.md              this file
```

## What we have verified end to end

Every one of these claims is something we actually ran, not something we
are asserting from the manuscript text alone:

- **The four demonstration scripts validate.**
  `python3 compiler/Main.py examples/titration.gesl chemistry` (and the
  matching command for `dissection.gesl`/biology, `pendulum.gesl`/physics,
  `bridge.gesl`/engineering) all report `VALID`.
- **The reference analyser correctly detects all six diagnostic
  categories** (`DuplicateIdentifier`, `ArityMismatch`, `TypeMismatch`,
  `UndefinedOperation`, `InvalidTrigger`, `ParameterError`), each with a
  precise, correctly attributed source line — `tests/test_analyzer.py`
  checks this; `python3 -m unittest tests.test_analyzer -v` passes all
  9 tests.
- **The RQ4 methodology reproduces at 100% accuracy on a demo corpus.**
  `evaluation/run_diagnostics.py` builds 12 fault cases + 4 controls
  from the real example scripts and reports 100% category accuracy,
  100% line accuracy, 0% false positives, 0% false negatives.
- **The Theorem 4 trace-validation tooling reproduces Table 17
  exactly.** `evaluation/run_theoretical_trace.py`, run against all
  four example scripts, outputs 51/47/52 (titration), 18/12/19
  (dissection), 25/23/26 (pendulum), and 33/31/34 (bridge) for exec
  invocations / holds evaluations / reduction steps — matching the
  manuscript's Table 17 to the digit.
- **The grammar compiles.** `grammar/GESL.g4` builds cleanly under
  ANTLR4 4.11 (`antlr4 GESL.g4`), with no errors or warnings, including
  after we fixed a lexical ambiguity between `MAT`/`TYPE_MAT`/`OP`/`KEY`
  (see the grammar file's own header comment) and a bracket-list
  argument form (`criteria=[a, b]`) `dissection.gesl` needs.
- **The RQ2 benchmark runs and measures real latency**, not a
  simulated fallback: `benchmarks/run_benchmarks.py` imports the
  reference analyser directly and times it; it has no
  "analyser-not-found, substitute a plausible number" code path.

## What we have not included

- **The full Unity project** `unity/TraceLogger.cs` and `codegen/`'s
  generated files attach to: the `RuntimeController` GameObject,
  per-vocabulary component prefabs, and the SIMEDULAB scenes
  Section 9.4 of the manuscript describes. This is a substantially
  larger, binary-asset-heavy artefact than the C#/Python source the
  rest of this repository consists of.
- **The original 30-case author-constructed and 20-case externally
  constructed RQ4 fault suites' `.gesl` source files.** Their result
  data (ground truth, detected category, detected line, for every
  case) is in `data/RQ4/`, but we did not keep the individual fault
  files themselves. `evaluation/run_diagnostics.py`'s 12+4 demo corpus
  demonstrates the same methodology on files we do provide.
- **`data/raw_benchmark_results.csv` and `data/benchmark_summary.csv`**
  (RQ2's per-run timing data underlying Table 11). These are
  machine-specific measurements; `benchmarks/run_benchmarks.py`
  regenerates them on whatever machine runs it.

Every one of the directories above has its own `README.md` with more
detail on exactly what it contains and how to run it.

## Quick start

```bash
# Validate all four demonstration scripts
cd compiler
python3 Main.py ../examples/titration.gesl chemistry
python3 Main.py ../examples/dissection.gesl biology
python3 Main.py ../examples/pendulum.gesl physics
python3 Main.py ../examples/bridge.gesl engineering

# Run the full test suite
cd .. && python3 -m unittest tests.test_analyzer -v

# RQ2: static-analysis performance benchmark (Table 11)
python3 benchmarks/run_benchmarks.py

# RQ4 methodology demo (not Table 14/15's exact corpus, see data/README.md)
python3 evaluation/run_diagnostics.py

# Theorem 4 trace validation (Table 17)
for script in titration dissection pendulum bridge; do
  python3 evaluation/run_theoretical_trace.py examples/$script.gesl /tmp/${script}_a.json
  python3 evaluation/run_theoretical_trace.py examples/$script.gesl /tmp/${script}_b.json
  python3 evaluation/compare_traces.py /tmp/${script}_a.json /tmp/${script}_b.json
done
```

## Verifying the human-subjects results without running any code

RQ1's Cohen's kappa and RQ4's external-benchmark accuracy can both be
recomputed directly from the raw CSVs:

```python
# RQ1: kappa from the raw contingency table (expected: 0.8636)
import csv
rows = list(csv.DictReader(open("data/RQ1/RQ1_second_coder_results.csv")))
a = b = c = d = 0
for r in rows:
    o, s = int(r["original_coding_team"]), int(r["second_coder_coding"])
    if o == 1 and s == 1: a += 1
    elif o == 1 and s == 0: b += 1
    elif o == 0 and s == 1: c += 1
    else: d += 1
N = len(rows)
Po = (a + d) / N
Pe = ((a + b) * (a + c) + (c + d) * (b + d)) / (N * N)
print("kappa =", round((Po - Pe) / (1 - Pe), 4))
```

```python
# RQ4 (external suite): category accuracy (expected: 1.0)
import csv
rows = list(csv.DictReader(open("data/RQ4/RQ4_external_benchmark_results.csv")))
fault = [r for r in rows if r["type"] == "fault"]
print("category accuracy:", sum(int(r["category_match"]) for r in fault) / len(fault))
```

## Data availability statement (as it appears in the manuscript)

> The replication package exists at
> https://github.com/ericokameni/GESL, and every number reported in
> Sections 7.2 (RQ2) and 7.4 (RQ4) is produced by running the code
> inside it, not hand-entered.

## License

MIT — see `LICENSE`.

## Citation

If you use this repository, please cite the manuscript above (full
citation details to be updated once the paper is assigned a DOI/volume
by the Journal of Computer Languages).

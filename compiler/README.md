# compiler/

The reference implementation the manuscript distinguishes, in Section 4
("Compiler Architecture"), from the full ANTLR4/C#/Unity pipeline
(`../codegen/`, `../unity/`): a small, dependency-free Python program
that we run directly, not through ANTLR4, to produce every number
reported under RQ2 (`../benchmarks/`) and RQ4 (`../evaluation/`).

## Files

- `gesl_analyzer.py` — `GESLParser` (parses the `Materials:` /
  `Operations:` structure Listing 1 defines into an AST) and
  `SemanticAnalyzer` (Algorithm 1: builds the material symbol table
  Sigma, then type-checks every OpCall against the vocabulary's Delta,
  reporting one of six diagnostic categories — `DuplicateIdentifier`,
  `ArityMismatch`, `TypeMismatch`, `UndefinedOperation`,
  `InvalidTrigger`, `ParameterError` — Section 7.4 discusses).
- `domain_vocabularies.py` — the four vocabularies (chemistry, biology,
  physics, engineering), each defining the subtype hierarchy, default
  parameters, and operation signatures for exactly the operations the
  matching script under `../examples/` uses.
- `Main.py` — a command-line entry point:
  `python3 Main.py <script.gesl> <vocabulary>`.

## Running it

```bash
cd compiler
python3 Main.py ../examples/titration.gesl chemistry
# VALID (0.3ms)
python3 Main.py ../examples/pendulum.gesl physics
python3 Main.py ../examples/bridge.gesl engineering
python3 Main.py ../examples/dissection.gesl biology
```

All four demonstration scripts validate against their matching
vocabulary; `../tests/test_analyzer.py` checks this (and each of the
six fault categories, and the four vocabularies' acyclicity) as part of
its test suite:

```bash
cd .. && python3 -m unittest tests.test_analyzer -v
```

## Scope

This is not a generated ANTLR4 visitor and does not claim ANTLR4-level
grammar coverage — see `../grammar/GESL.g4`'s own header note on what it
omits (chiefly the per-domain-vocabulary lexical token lists). We wrote
`GESLParser` specifically to cover the constructs the four demonstration
scripts and the RQ2/RQ4 benchmarks exercise: the `Materials:` /
`Operations:` block structure, comma- and semicolon-separated lists
(bracket- and paren-aware, so a `criteria=[a, b]` argument's internal
comma does not split the outer argument list), keyword and positional
arguments, and `until`-guarded OpCalls. A construct outside that scope
(e.g. nested trigger conditions, or a construct not yet in the grammar
per Section 8's discussion) is not guaranteed to parse.

# tests/

`test_analyzer.py` is a `unittest` suite for `../compiler/`:

- `TestFourDemonstrationScripts` — every script under `../examples/`
  validates against its matching vocabulary (the same check
  `../evaluation/run_diagnostics.py`'s control cases perform).
- `TestSixFaultCategories` — one minimal example per diagnostic
  category (`DuplicateIdentifier`, `ArityMismatch`, `TypeMismatch`,
  `UndefinedOperation`, `InvalidTrigger`, `ParameterError`), each using
  the real chemistry vocabulary's signatures rather than an invented
  mini-vocabulary.
- `TestSubtyping` — valid subtyping is accepted (Definition 4), and all
  four shipped vocabularies are acyclic (Definition 1).

Every test goes through the real `GESLParser`, not a hand-rolled
stand-in, so a parser regression is caught here too.

## Running the suite

```bash
cd ..
python3 -m unittest tests.test_analyzer -v
```

```
test_all_four_scripts_are_valid ... ok
test_arity_mismatch ... ok
test_duplicate_identifier ... ok
test_invalid_trigger ... ok
test_parameter_error ... ok
test_type_mismatch ... ok
test_undefined_operation ... ok
test_acyclic_vocabulary ... ok
test_valid_subtype_accepted ... ok

Ran 9 tests in 0.005s

OK
```

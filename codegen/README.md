# codegen/

The C#/Unity code-generation implementation corresponding to Section 4.2
of the manuscript.

## Table 4 mapping, as implemented here

| GESL construct | Generated C# construct | Implementation |
|---|---|---|
| Simulation | `Sequencer` MonoBehaviour | `CodeGenerator.GenerateSequencer` |
| Operation (untriggered) | `void` method | `Templates.UntriggeredOperation` |
| Operation (guarded) | `IEnumerator` coroutine | `Templates.GuardedOperation` |
| Material type | Unity component reference | `UnityTypeMapper` |

## Files

- `AST.cs` — the AST node types (`SimulationNode`, `MaterialNode`,
  `OperationNode`, `ActionNode`) `CodeGenerator.cs` consumes. These
  mirror the AST structure Section 4.1 describes closely enough for
  `CodeGenerator.cs` to compile and run standalone; we do not check in
  ANTLR4's own generated parser/visitor code here, since ANTLR4
  regenerates it from `../grammar/GESL.g4` at build time rather than
  shipping it as source.
- `CodeGenerator.cs` — walks a `SimulationNode` and emits one
  `<Simulation>Sequencer.cs` file plus one file per Operation.
- `Templates.cs` — the two C# string templates
  (`UntriggeredOperation`, `GuardedOperation`) `CodeGenerator.cs` fills
  in. `GuardedOperation` is the template Listing 2 shows: a
  `while (true)` loop implementing Rule E-Wait/E-Trigger, with a
  `yield return null` realising Definition 8's frame-update
  correspondence, and calls into `../unity/TraceLogger.cs` for the
  Theorem 4 trace-validation instrumentation (Section 7.6).
- `UnityTypeMapper.cs` — the GESL-type-to-Unity-component lookup table
  Proposition 4 (soundness of the generated mapping) needs; it throws
  at generation time, not at Unity runtime, if a Material's declared
  type has no registered Unity component.

## Keeping this in step with `../compiler/`

`UnityTypeMapper.cs`'s type list and `../compiler/domain_vocabularies.py`'s
vocabularies are two independent implementations of the same
Sigma/Delta information — one for code generation, one for the
reference analyser used in RQ2/RQ4. We list every Material type the
four demonstration scripts under `../examples/` actually declare in
both, and keep them manually synchronised: if you add a new operation
or Material type to a vocabulary, add the matching entry here too.

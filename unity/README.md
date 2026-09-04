# unity/

`TraceLogger.cs` is the Unity instrumentation component for the
Theorem 4 trace-validation study (Section 7.6): a singleton
`MonoBehaviour` that the generated code (`../codegen/Templates.cs`)
calls into via `TraceLogger.Instance.LogExec(...)` and
`TraceLogger.Instance.LogHolds(...)`, buffering every exec/holds event
and serialising them to `../data/trace/unity_runtime_trace.json` on
application quit (or on demand via `SaveTrace()`).

## What we have not included here

The full Unity project this component attaches to — the
`RuntimeController` GameObject, the generated per-Operation
`MonoBehaviour`/coroutine files `../codegen/CodeGenerator.cs` emits,
prefabs for each domain vocabulary's Unity components
(`../codegen/UnityTypeMapper.cs`'s targets), and the SIMEDULAB scenes
Section 9.4 describes — is not in this repository. `TraceLogger.cs`
is written against that project's expected structure (see its own
header comment), but attaching it and actually running a Unity build
requires the Unity project itself, which is a substantially larger,
binary-asset-heavy artefact than the C#/Python source this repository
otherwise consists of.

## How the pieces fit together

```
../grammar/GESL.g4  --(ANTLR4)-->  parser/lexer  --+
                                                     |
../examples/*.gesl  ------------------------------->+--> AST --> ../codegen/CodeGenerator.cs
                                                                        |
                                                                        v
                                                        generated <Simulation>Sequencer.cs
                                                        + one .cs file per Operation
                                                        (using ../codegen/Templates.cs,
                                                         instrumented with TraceLogger calls)
                                                                        |
                                                                        v
                                                              Unity project (not included)
                                                                        |
                                                                        v
                                                   data/trace/unity_runtime_trace.json
                                                                        |
                                                                        v
                                          ../evaluation/compare_traces.py  <-- ../evaluation/run_theoretical_trace.py
```

We validated the right-hand path (the reference Python semantics,
`run_theoretical_trace.py`, against itself and against
`compare_traces.py`) end to end; we have not re-run the left-hand path
(ANTLR4 through an actual Unity build) as part of assembling this
repository package, since it requires the Unity editor and project we
did not include.

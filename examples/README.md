# examples/ — the four demonstration scripts

| File | Domain | OpCalls | Provenance |
|---|---|---|---|
| `titration.gesl` | Chemistry | 6 | Verbatim from the manuscript (Listing, Section 5.1) |
| `pendulum.gesl` | Physics | 4 | Verbatim from the manuscript (Listing, Section 5.3) |
| `bridge.gesl` | Engineering | 4 | Verbatim from the manuscript (Listing, Section 5.4) |
| `dissection.gesl` | Biology | 8 | Reconstruction — see note below |

These are the four cross-domain demonstration scripts we reference
throughout the paper's evaluation (Section 5, the RQ1 expressiveness
taxonomy alignment, the RQ3 authoring-effort study tasks, and the
Theorem 4 trace-validation study of Section 7.6 / Table 17). Every file
validates against its matching vocabulary in `../compiler/`:

```bash
cd ../compiler
python3 Main.py ../examples/titration.gesl chemistry    # VALID
python3 Main.py ../examples/dissection.gesl biology      # VALID
python3 Main.py ../examples/pendulum.gesl physics        # VALID
python3 Main.py ../examples/bridge.gesl engineering       # VALID
```

## Note on `dissection.gesl`

Section 5.2 describes this script's structure in prose (typed material
declarations using `cutting_tool`/`organ`/`measuring_tool`; the same
`until`-guarded conditional-sequencing construct used for the titration
endpoint, here as `incise(...) until expose(...)`; followed by
`compare` and `evaluate_student` operations) but we do not print a full
source listing the way we do for the other three scripts. We therefore
wrote `dissection.gesl` as a **reconstruction** matching that prose
description and the OpCall/guard counts already published in Table 17
(8 OpCalls, 1 guarded, 18 exec invocations, 12 holds evaluations, 19
reduction steps) exactly.

## A caught inconsistency, corrected

While assembling this directory and cross-checking each `.gesl` file
against Table 17's OpCalls column, we found that `pendulum.gesl` has 4
operations (`set_angle`, `release`, `record_time`, `calculate_period`),
not the 5 an earlier internal draft of Table 17 reported. We corrected
Table 17 and `../data/trace/trace_validation_results.csv` accordingly
(OpCalls=4, Exec invocations=25, Final step count=26 for the pendulum
script; Holds evaluations=23 is unchanged) — exactly the kind of
cross-artefact inconsistency a careful reviewer might otherwise have
caught by counting the operations in the listing.

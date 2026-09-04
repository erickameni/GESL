# GESL Tutorial (participant version, used for RQ3 training)

This is the reference document participants could consult at any point
during the RQ3 authoring sessions. It covers exactly the constructs needed
for Task A (titration) and Task B (dissection); it does not cover the full
grammar (see the paper's Appendix A / `grammar/GESL.g4` for that).

## 1. Overview

A GESL script has two blocks:

```
Materials:
  <material declarations, comma-separated>

Operations:
  <operation calls, semicolon-separated>
```

`Materials` declares the entities your simulation manipulates. `Operations`
declares what happens to them, in order.

## 2. Declaring materials

```
Materials:
  HCl   : acid(concentration=0.1M),
  NaOH  : base(concentration=0.1M),
  phenolphthalein : indicator,
  burette : measuring_tool(precision=0.1mL),
  erlenmeyer : glassware(volume=250mL)
```

Each line is `name : type(parameter=value, ...)`. Parameters have defaults,
so you only need to write the ones that differ from the default for that
type. Types come from a domain vocabulary (chemistry, biology, physics, or
engineering, depending on the task) — you do not define new types
yourself.

## 3. Subtyping

Some types are declared as subtypes of others in the domain vocabulary
(e.g. every `acid` is also a `reagent`). An operation that expects a
`reagent` will therefore also accept an `acid` or a `base`. If you pass a
material whose type is unrelated to what an operation expects (e.g. an
`actuator` where a `sensor` is expected), the compiler rejects the script
with a type error naming the offending line.

## 4. Calling operations

```
Operations:
  transfer(volume=25mL, source=HCl, target=erlenmeyer);
  add_drop(quantity=3, substance=phenolphthalein, target=erlenmeyer);
  fill(burette, NaOH);
```

Each operation is `name(arguments)`, separated by semicolons. Operations
run in the order written. Each operation has a fixed signature (declared
parameter types) in the domain vocabulary; the compiler checks your call
against it.

## 5. The `until` construct (guarded / triggered operations)

Some operations need to keep happening until a condition becomes true —
for example, pouring titrant until the indicator changes colour:

```
  titrate(titrant=NaOH, target=erlenmeyer)
    until visual_change(color=pink);
```

Read this as: "keep executing `titrate` until `visual_change(color=pink)`
becomes true." Internally, this compiles to a loop that re-checks the
condition each simulation frame; you do not need to write the loop
yourself, or think about frames — just write the operation and the
condition you are waiting for.

## 6. A complete example (Task A reference)

```
Materials:
  HCl   : acid(concentration=0.1M),
  NaOH  : base(concentration=0.1M),
  phenolphthalein : indicator,
  burette : measuring_tool(precision=0.1mL),
  erlenmeyer : glassware(volume=250mL)

Operations:
  transfer(volume=25mL, source=HCl, target=erlenmeyer);
  add_drop(quantity=3, substance=phenolphthalein, target=erlenmeyer);
  fill(burette, NaOH);
  titrate(titrant=NaOH, target=erlenmeyer)
    until visual_change(color=pink);
  record_volume(burette);
  calculate_concentration(HCl);
```

This declares the glassware, reagents, and indicator; pours the acid and
indicator into the flask; fills the burette; titrates until the
equivalence-point colour change; then records the volume poured and
computes the concentration.

## 7. Error messages

If your script has a mistake, the compiler reports the failing rule, the
declaration it conflicts with, and (where possible) a suggested fix, e.g.:

```
error[T-OP] line 9: 'measure(fan)' is not well-typed.
  fan : actuator (declared line 4)
  measure : sensor -> float
  'actuator' is not a subtype of 'sensor'.
  hint: did you mean to declare 'fan' with a sensor-typed material,
        or call 'control(fan, ...)' instead of 'measure(fan)'?
```

Read the declared type, the expected type, and the hint before changing
your script.

## 8. What you do NOT need to write

You do not write any general-purpose code (no loops, no classes, no
`MonoBehaviour`, no coroutines). If a task seems to require something GESL
does not support, ask the observer rather than trying to work around it in
GESL — this is useful data for the study either way.

## 9. Where to find domain vocabulary for your task

For Task A (titration), the chemistry vocabulary defines the types and
operations used above (`acid`, `base`, `indicator`, `measuring_tool`,
`glassware`, `transfer`, `add_drop`, `fill`, `titrate`,
`record_volume`, `calculate_concentration`).

For Task B (dissection), the biology vocabulary defines the equivalent
anatomical types and operations (`organ`, `organ_region`, `incise`,
`expose`, `compare`, `evaluate_student`); ask the observer for the
biology-vocabulary reference sheet if it was not already provided.

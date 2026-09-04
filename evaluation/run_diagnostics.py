#!/usr/bin/env python3
"""
RQ4-style diagnostic-quality demonstration (Section 7.4 methodology).

The 30-case author-constructed suite and 20-case externally constructed
suite Table 14/15 report on were built by hand, by us and by an
independent evaluator respectively (protocols/RQ4_external_
benchmark_protocol.md); their result data is in ../data/RQ4/, but we
did not keep the individual .gesl fault files themselves in this
repository, so we cannot regenerate Table 14's exact 30+10 figures here.

What we do instead: generate a small, genuinely-injected fault corpus
(one or two instances of each of the six fault categories, built by
mutating the four real demonstration scripts at known locations) and
run it through the same reference analyser, so category accuracy and
line-localisation accuracy are computed the same way the manuscript
describes and are independently checkable end to end -- not a stand-in
for Table 14's published numbers, but a small corpus anyone can extend.
"""

import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "compiler"))
from gesl_analyzer import analyze_file  # noqa: E402

EXAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "examples")
SUITE_DIR = os.path.join(os.path.dirname(__file__), "test_suites", "demo_suite")
OUTPUT_CSV = os.path.join(os.path.dirname(__file__), "..", "data", "RQ4",
                          "demo_suite_results.csv")

# Each entry: (case_id, base_script, vocab, mutation, expected_category)
# `mutation` is (original_substring, replacement_substring); it must
# match exactly one location in the base script, so the injected fault
# -- and its expected line -- are unambiguous.
FAULT_CASES = [
    ("F01_duplicate_material", "titration.gesl", "chemistry",
     ("erlenmeyer : glassware(volume=250mL)",
      "erlenmeyer : glassware(volume=250mL),\n  erlenmeyer : glassware(volume=250mL)"),
     "DuplicateIdentifier"),
    ("F02_duplicate_material", "dissection.gesl", "biology",
     ("specimen : organ(species=bovine),",
      "specimen : organ(species=bovine),\n  specimen : organ(species=bovine),"),
     "DuplicateIdentifier"),

    ("F03_arity_mismatch", "pendulum.gesl", "physics",
     ("set_angle(protractor, pendulum_bob, angle=15deg);",
      "set_angle(protractor, pendulum_bob);"),
     "ArityMismatch"),
    ("F04_arity_mismatch", "bridge.gesl", "engineering",
     ("apply_load(weight_set, bridge_model, increment=5N)",
      "apply_load(weight_set, bridge_model)"),
     "ArityMismatch"),

    ("F05_type_mismatch", "bridge.gesl", "engineering",
     ("measure(load_cell);", "measure(weight_set);"),
     "TypeMismatch"),
    ("F06_type_mismatch", "titration.gesl", "chemistry",
     ("calculate_concentration(HCl);", "calculate_concentration(erlenmeyer);"),
     "TypeMismatch"),

    ("F07_undefined_operation", "dissection.gesl", "biology",
     ("compare(specimen, reference_model,", "compares(specimen, reference_model,"),
     "UndefinedOperation"),
    ("F08_undefined_operation", "pendulum.gesl", "physics",
     ("calculate_period(pendulum_bob, stopwatch);", "compute_period(pendulum_bob, stopwatch);"),
     "UndefinedOperation"),

    ("F09_invalid_trigger", "titration.gesl", "chemistry",
     ("until visual_change(color=pink);", "until colour_shift(color=pink);"),
     "InvalidTrigger"),
    ("F10_invalid_trigger", "bridge.gesl", "engineering",
     ("until deflection_exceeds(strain_gauge, limit=2mm);",
      "until deflection_exceeded(strain_gauge, limit=2mm);"),
     "InvalidTrigger"),

    ("F11_parameter_error", "pendulum.gesl", "physics",
     ("angle=15deg", "angel=15deg"),
     "ParameterError"),
    ("F12_parameter_error", "dissection.gesl", "biology",
     ("max_score=100", "maximum_score=100"),
     "ParameterError"),
]

# Unmodified scripts, included as controls (expected: no error).
CONTROL_CASES = [
    ("C01_valid", "titration.gesl", "chemistry"),
    ("C02_valid", "dissection.gesl", "biology"),
    ("C03_valid", "pendulum.gesl", "physics"),
    ("C04_valid", "bridge.gesl", "engineering"),
]


def build_suite():
    os.makedirs(SUITE_DIR, exist_ok=True)
    manifest = []

    for case_id, base_name, vocab, (find, replace), expected_category in FAULT_CASES:
        with open(os.path.join(EXAMPLES_DIR, base_name)) as f:
            content = f.read()
        if find not in content:
            raise RuntimeError(
                f"{case_id}: expected substring not found in {base_name} -- "
                f"the example script changed since this fault case was written."
            )
        mutated = content.replace(find, replace, 1)
        out_path = os.path.join(SUITE_DIR, f"{case_id}.gesl")
        with open(out_path, "w") as f:
            f.write(mutated)

        # Precise expected line: count newlines up to the start of the
        # replacement text's first line, by character offset (not a
        # fragile re-search of the mutated text, which can match an
        # earlier, unrelated occurrence of the same short substring).
        offset = mutated.index(replace)
        expected_line = mutated.count("\n", 0, offset) + 1

        manifest.append({
            "case_id": case_id, "path": out_path, "vocab": vocab,
            "expected_category": expected_category, "expected_line": expected_line,
            "is_control": False,
        })

    for case_id, base_name, vocab in CONTROL_CASES:
        src = os.path.join(EXAMPLES_DIR, base_name)
        out_path = os.path.join(SUITE_DIR, f"{case_id}.gesl")
        with open(src) as f:
            content = f.read()
        with open(out_path, "w") as f:
            f.write(content)
        manifest.append({
            "case_id": case_id, "path": out_path, "vocab": vocab,
            "expected_category": "NONE", "expected_line": None,
            "is_control": True,
        })

    return manifest


def run_suite(manifest):
    results = []
    for case in manifest:
        success, elapsed, errors = analyze_file(case["path"], case["vocab"])

        if case["is_control"]:
            category_match = success  # a control case is "correct" iff no error fired
            line_match = success
            detected_category = "NONE" if success else (errors[0].type if errors else "NONE")
            detected_line = None if success else (errors[0].line if errors else None)
        else:
            detected_category = errors[0].type if errors else "NONE"
            detected_line = errors[0].line if errors else None
            category_match = detected_category == case["expected_category"]
            line_match = detected_line == case["expected_line"]

        results.append({
            "case_id": case["case_id"],
            "is_control": case["is_control"],
            "expected_category": case["expected_category"],
            "detected_category": detected_category,
            "category_match": category_match,
            "expected_line": case["expected_line"],
            "detected_line": detected_line,
            "line_match": line_match,
            "false_positive": case["is_control"] and not success,
            "false_negative": (not case["is_control"]) and success,
        })
    return results


def main():
    manifest = build_suite()
    results = run_suite(manifest)

    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    with open(OUTPUT_CSV, "w", newline="") as f:
        fieldnames = list(results[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    fault_results = [r for r in results if not r["expected_category"] == "NONE"]
    control_results = [r for r in results if r["expected_category"] == "NONE"]

    cat_acc = sum(r["category_match"] for r in fault_results) / len(fault_results)
    line_acc = sum(r["line_match"] for r in fault_results) / len(fault_results)
    fp_rate = sum(r["false_positive"] for r in control_results) / len(control_results)
    fn_rate = sum(r["false_negative"] for r in fault_results) / len(fault_results)

    print(f"Demo diagnostic suite: {len(fault_results)} fault cases, "
          f"{len(control_results)} control cases")
    print(f"Category accuracy:  {cat_acc * 100:.1f}%")
    print(f"Line accuracy:      {line_acc * 100:.1f}%")
    print(f"False-negative rate: {fn_rate * 100:.1f}%")
    print(f"False-positive rate: {fp_rate * 100:.1f}%")
    print(f"\nPer-case results: {OUTPUT_CSV}")

    for r in results:
        if not r["category_match"] or not r["line_match"]:
            print(f"  MISMATCH {r['case_id']}: expected "
                  f"{r['expected_category']}@{r['expected_line']}, got "
                  f"{r['detected_category']}@{r['detected_line']}")


if __name__ == "__main__":
    main()

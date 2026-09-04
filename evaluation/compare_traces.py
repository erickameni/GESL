#!/usr/bin/env python3
"""
Automatic comparator for the Theorem 4 trace-validation study
(protocols/theorem4_trace_validation_protocol.md, Table 17): compares a
Unity-exported trace (../unity/TraceLogger.cs's output) against a
theoretical trace (run_theoretical_trace.py's output).

Both files hold the same schema, a flat JSON list of event objects:
    {"step_id": int, "type": "exec"|"holds", "op": str,
     "args": [str, ...], "result": bool|null}

Usage:
    python3 compare_traces.py <unity_trace.json> <theoretical_trace.json>
"""

import json
import sys


def load_events(path):
    with open(path) as f:
        return json.load(f)


def compare_traces(unity_trace_path, theoretical_trace_path, verbose=True):
    unity_trace = load_events(unity_trace_path)
    theo_trace = load_events(theoretical_trace_path)

    # 1. exec sequence: operation names, in order.
    unity_ops = [e["op"] for e in unity_trace if e["type"] == "exec"]
    theo_ops = [e["op"] for e in theo_trace if e["type"] == "exec"]
    ops_match = unity_ops == theo_ops
    if verbose:
        print(f"EXEC trace: {'exact match' if ops_match else 'DIFFERENCE DETECTED'} "
              f"({len(unity_ops)} vs {len(theo_ops)} invocations)")

    # 2. holds sequence: boolean results, in order.
    unity_holds = [e["result"] for e in unity_trace if e["type"] == "holds"]
    theo_holds = [e["result"] for e in theo_trace if e["type"] == "holds"]
    holds_match = unity_holds == theo_holds
    if verbose:
        print(f"HOLDS trace: {'exact match' if holds_match else 'DIFFERENCE DETECTED'} "
              f"({len(unity_holds)} vs {len(theo_holds)} evaluations)")

    # 3. Final step count (Table 17): E-Op + E-Wait + E-Trigger
    # applications. E-Wait bundles one exec + one holds=false into a
    # single reduction step, so we do not simply count trace events;
    # we count exec events (each exec belongs to exactly one E-Op or
    # E-Wait step) plus holds=true events (each belongs to exactly one
    # E-Trigger step, and is the only event that step produces).
    def reduction_steps(trace):
        exec_events = sum(1 for e in trace if e["type"] == "exec")
        trigger_events = sum(1 for e in trace if e["type"] == "holds" and e["result"] is True)
        return exec_events + trigger_events

    unity_steps = reduction_steps(unity_trace)
    theo_steps = reduction_steps(theo_trace)
    steps_match = unity_steps == theo_steps
    if verbose:
        print(f"Final step count: {'exact match' if steps_match else 'MISMATCH'} "
              f"({unity_steps} vs {theo_steps})")

    overall = ops_match and holds_match and steps_match
    if verbose:
        print(f"\nOverall: {'MATCH' if overall else 'NO MATCH'}")
    return overall


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    ok = compare_traces(sys.argv[1], sys.argv[2])
    sys.exit(0 if ok else 1)

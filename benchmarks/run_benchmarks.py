#!/usr/bin/env python3
"""
RQ2 benchmark runner: static-analysis performance (Section 7.2, Table 11).

We generate synthetic GESL scripts of 8 sizes (10 to 5,000 lines) by
reusing titration.gesl's Materials block unchanged and repeating its six
parsed OpCalls (randomly, with replacement) to fill the Operations
block, then time ../compiler/gesl_analyzer.py's parse-and-check pipeline
on each synthetic script, 30 times per size, and write the raw and
summary CSVs Table 11 reports.

We call the reference analyser as a Python import, not a subprocess: it
is a pure-Python, dependency-free module, so importing it directly both
avoids process-startup overhead skewing the latency measurement and
removes any need for a "compiler not found" fallback path. If the
import fails, this script fails loudly (an ImportError propagates to a
non-zero exit code) rather than silently substituting synthetic timing
data for a real measurement -- we would rather this script crash than
quietly write numbers to Table 11's CSV that were never actually
measured.
"""

import os
import sys
import csv
import random
import statistics

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(BASE_DIR, "..", "examples", "titration.gesl")
DATA_DIR = os.path.join(BASE_DIR, "..", "data")
RAW_CSV = os.path.join(DATA_DIR, "raw_benchmark_results.csv")
SUMMARY_CSV = os.path.join(DATA_DIR, "benchmark_summary.csv")

SCRIPT_SIZES = [10, 50, 100, 500, 1000, 2000, 3000, 5000]  # lines
RUNS_PER_SIZE = 30

sys.path.insert(0, os.path.join(BASE_DIR, "..", "compiler"))
from gesl_analyzer import GESLParser, SemanticAnalyzer  # noqa: E402
from domain_vocabularies import DomainVocabulary  # noqa: E402


def load_operation_templates(template_path):
    """Parses titration.gesl and returns (materials_block_text,
    [serialised_opcall_string, ...]) so synthetic scripts stay
    syntactically and semantically valid: every generated operation call
    reuses a real OpCall from the real script, so it type-checks against
    the same Materials block against which it was originally written."""
    with open(template_path) as f:
        content = f.read()

    materials_text = content.split("Materials:", 1)[1].split("Operations:", 1)[0].strip()

    sim = GESLParser(content).parse(template_path)
    serialised = [_serialise_opcall(op) for op in sim.operations]
    return materials_text, serialised


def _serialise_opcall(op):
    def fmt_args(args):
        return ", ".join(f"{k}={v}" if k else v for k, v in args)

    call = f"{op.name}({fmt_args(op.args)})"
    if op.trigger is not None:
        call += f" until {op.trigger.name}({fmt_args(op.trigger.args)})"
    return call + ";"


def generate_synthetic_script(target_lines, materials_text, op_templates, output_path):
    with open(output_path, "w") as f:
        f.write("Materials:\n")
        f.write(materials_text + "\n\n")
        f.write("Operations:\n")
        for _ in range(target_lines):
            f.write("  " + random.choice(op_templates) + "\n")


def time_analysis(script_path, vocab):
    """Times parsing + semantic analysis only (matching the manuscript's
    RQ2 methodology), by calling the reference implementation directly
    rather than through analyze_file (which also re-reads the file from
    disk and re-instantiates the vocabulary; here we hold the file
    content and vocabulary constant across the 30 repetitions per size,
    to isolate parse+check latency from I/O and vocabulary-construction
    overhead)."""
    import time
    with open(script_path) as f:
        content = f.read()

    start = time.perf_counter()
    ast = GESLParser(content).parse(script_path)
    SemanticAnalyzer(vocab).check_simulation(ast)
    return time.perf_counter() - start


def calculate_statistics(latencies):
    latencies = sorted(latencies)
    mean = statistics.mean(latencies)
    median = statistics.median(latencies)
    stdev = statistics.stdev(latencies) if len(latencies) > 1 else 0.0
    p95 = latencies[min(int(len(latencies) * 0.95), len(latencies) - 1)]
    p99 = latencies[min(int(len(latencies) * 0.99), len(latencies) - 1)]
    return mean, median, stdev, p95, p99


def main():
    print("RQ2 static-analysis performance benchmark")
    print(f"Sizes: {SCRIPT_SIZES}  |  Runs per size: {RUNS_PER_SIZE}")

    os.makedirs(DATA_DIR, exist_ok=True)
    materials_text, op_templates = load_operation_templates(TEMPLATE_PATH)
    print(f"Loaded {len(op_templates)} operation-call templates from titration.gesl")

    vocab = DomainVocabulary("chemistry")
    temp_dir = os.path.join(BASE_DIR, "temp_scripts")
    os.makedirs(temp_dir, exist_ok=True)

    with open(RAW_CSV, "w", newline="") as raw_f, \
         open(SUMMARY_CSV, "w", newline="") as summary_f:
        raw_writer = csv.writer(raw_f)
        summary_writer = csv.writer(summary_f)
        raw_writer.writerow(["size_lines", "run_id", "latency_sec"])
        summary_writer.writerow(["size_lines", "mean_sec", "median_sec",
                                  "sd_sec", "p95_sec", "p99_sec"])

        for size in SCRIPT_SIZES:
            script_path = os.path.join(temp_dir, f"synthetic_{size}.gesl")
            generate_synthetic_script(size, materials_text, op_templates, script_path)

            latencies = []
            for run_id in range(1, RUNS_PER_SIZE + 1):
                latency = time_analysis(script_path, vocab)
                latencies.append(latency)
                raw_writer.writerow([size, run_id, f"{latency:.6f}"])

            mean, median, sd, p95, p99 = calculate_statistics(latencies)
            summary_writer.writerow([size, f"{mean:.6f}", f"{median:.6f}",
                                      f"{sd:.6f}", f"{p95:.6f}", f"{p99:.6f}"])
            print(f"  {size:5d} lines  mean={mean*1000:.3f}ms  "
                  f"median={median*1000:.3f}ms  sd={sd*1000:.3f}ms")

    for f in os.listdir(temp_dir):
        os.remove(os.path.join(temp_dir, f))
    os.rmdir(temp_dir)

    print(f"\nRaw data:     {RAW_CSV}")
    print(f"Summary data: {SUMMARY_CSV}")


if __name__ == "__main__":
    main()

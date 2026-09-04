#!/usr/bin/env python3
"""
Main entry point for the GESL Reference Compiler/Analyzer.
Used by the benchmarking scripts and RQ4 evaluation.
"""

import sys
import os

# Ensure we can import the analyzer if run as a script
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from gesl_analyzer import analyze_file, DiagnosticError

def main():
    if len(sys.argv) < 2:
        print("Usage: python Main.py <script_file.gesl> [vocabulary_name]")
        print("Vocabulary options: chemistry, biology, physics, engineering")
        sys.exit(1)

    script_path = sys.argv[1]
    vocab_name = sys.argv[2] if len(sys.argv) > 2 else "chemistry"

    if not os.path.exists(script_path):
        print(f"Error: File not found: {script_path}")
        sys.exit(1)

    try:
        success, elapsed, errors = analyze_file(script_path, vocab_name)
        
        if success:
            print(f"VALID ({elapsed*1000:.4f}ms)")
            sys.exit(0)
        else:
            print(f"INVALID ({elapsed*1000:.4f}ms)")
            for err in errors:
                print(f"  [{err.type}] {err.message}")
            sys.exit(1)
            
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(2)

if __name__ == "__main__":
    main()
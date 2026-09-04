"""
Unit tests for the GESL reference implementation (../compiler/).

Unlike an earlier version of this file, every test here goes through
the real GESLParser (not a separate, hand-rolled mini-parser bypassing
the production parsing code), so a regression in GESLParser itself
would be caught here too, not only a regression in SemanticAnalyzer.
"""

import os
import sys
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "compiler"))

from gesl_analyzer import GESLParser, SemanticAnalyzer, analyze_file  # noqa: E402
from domain_vocabularies import DomainVocabulary  # noqa: E402

EXAMPLES_DIR = os.path.join(REPO_ROOT, "examples")


def check(source_text, vocab_name="chemistry"):
    """Parses and checks a GESL source string; returns (success, errors)."""
    sim = GESLParser(source_text).parse("test")
    analyzer = SemanticAnalyzer(DomainVocabulary(vocab_name))
    success = analyzer.check_simulation(sim)
    return success, analyzer.errors


class TestFourDemonstrationScripts(unittest.TestCase):
    """Every script under ../examples/ must validate against its
    matching vocabulary: this is the same check
    ../evaluation/run_diagnostics.py's control cases perform, kept here
    too so `python3 -m unittest` alone catches a regression without
    needing to run the diagnostics script."""

    SCRIPTS = [
        ("titration.gesl", "chemistry"),
        ("dissection.gesl", "biology"),
        ("pendulum.gesl", "physics"),
        ("bridge.gesl", "engineering"),
    ]

    def test_all_four_scripts_are_valid(self):
        for filename, vocab in self.SCRIPTS:
            path = os.path.join(EXAMPLES_DIR, filename)
            with self.subTest(script=filename):
                success, elapsed, errors = analyze_file(path, vocab)
                self.assertTrue(success, f"{filename} should be valid. Errors: {errors}")


class TestSixFaultCategories(unittest.TestCase):
    """One minimal, self-contained example per fault category the
    reference analyser reports (Section 7.4's six categories); each
    uses the chemistry vocabulary's real transfer/fill/titrate
    signatures, not an invented mini-vocabulary, so these tests exercise
    exactly the Delta a real script would be checked against."""

    def test_duplicate_identifier(self):
        success, errors = check("""
            Materials:
              HCl : acid,
              HCl : acid
            Operations:
              transfer(volume=1mL, source=HCl, target=HCl);
        """)
        self.assertFalse(success)
        self.assertTrue(any(e.type == "DuplicateIdentifier" for e in errors))

    def test_arity_mismatch(self):
        success, errors = check("""
            Materials:
              HCl : acid,
              erlenmeyer : glassware
            Operations:
              transfer(volume=1mL, source=HCl);
        """)
        self.assertFalse(success)
        self.assertTrue(any(e.type == "ArityMismatch" for e in errors))

    def test_type_mismatch(self):
        success, errors = check("""
            Materials:
              burette : measuring_tool,
              erlenmeyer : glassware
            Operations:
              record_volume(erlenmeyer);
        """)
        self.assertFalse(success)
        self.assertTrue(any(e.type == "TypeMismatch" for e in errors))

    def test_undefined_operation(self):
        success, errors = check("""
            Materials:
              HCl : acid
            Operations:
              vaporize(HCl);
        """)
        self.assertFalse(success)
        self.assertTrue(any(e.type == "UndefinedOperation" for e in errors))

    def test_invalid_trigger(self):
        success, errors = check("""
            Materials:
              NaOH : base,
              erlenmeyer : glassware
            Operations:
              titrate(titrant=NaOH, target=erlenmeyer)
                until not_a_real_predicate(color=pink);
        """)
        self.assertFalse(success)
        self.assertTrue(any(e.type == "InvalidTrigger" for e in errors))

    def test_parameter_error(self):
        success, errors = check("""
            Materials:
              HCl : acid,
              erlenmeyer : glassware
            Operations:
              transfer(amount=1mL, source=HCl, target=erlenmeyer);
        """)
        self.assertFalse(success)
        self.assertTrue(any(e.type == "ParameterError" for e in errors))


class TestSubtyping(unittest.TestCase):
    def test_valid_subtype_accepted(self):
        """HCl:acid is a subtype of reagent (Definition 4); an operation
        declared to expect 'reagent' must accept it without error."""
        success, errors = check("""
            Materials:
              HCl : acid,
              erlenmeyer : glassware
            Operations:
              add_drop(quantity=1, substance=HCl, target=erlenmeyer);
        """)
        self.assertTrue(success, f"Unexpected errors: {errors}")

    def test_acyclic_vocabulary(self):
        """Definition 1 (well-formed vocabulary): every shipped
        vocabulary's subtype relation must be acyclic."""
        for name in ["chemistry", "biology", "physics", "engineering"]:
            with self.subTest(vocabulary=name):
                self.assertTrue(DomainVocabulary(name).validate_acyclic())


if __name__ == "__main__":
    unittest.main()

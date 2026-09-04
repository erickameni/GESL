"""
GESL reference parser and semantic analyser.

This is the "reference implementation" the manuscript distinguishes
(Section 4, "Compiler Architecture") from the full ANTLR4/C#/Unity
pipeline in ../codegen/ and ../unity/: a small, dependency-free Python
program covering the same grammar subset the four demonstration scripts
in ../examples/ use, which we run directly (not through ANTLR4) to
produce every number reported under RQ2 (../benchmarks/) and RQ4
(../evaluation/). It is not a generated ANTLR4 visitor and does not
claim ANTLR4-level grammar coverage (see grammar/GESL.g4's own header
note on what it omits); its job is to type-check and time exactly the
constructs the paper's examples and benchmarks exercise, quickly and
transparently.

Pipeline: source text -> GESLParser.parse() -> Simulation (materials +
OpCall list) -> SemanticAnalyzer.check_simulation() -> Algorithm 1's
three checks (duplicate identifiers, arity, subtyping).
"""

import time
from typing import List, Dict, Optional, Tuple

from domain_vocabularies import DomainVocabulary


# ----------------------------------------------------------------------
# AST
# ----------------------------------------------------------------------

class MaterialDecl:
    def __init__(self, name, type_name, params, line=None):
        self.name = name
        self.type_name = type_name
        self.params = params  # dict: param_name -> value string (never None)
        self.line = line


class OpCall:
    def __init__(self, name, args, trigger=None, line=None):
        self.name = name
        self.args = args              # list of (key_or_None, value_string)
        self.trigger = trigger        # OpCall or None (the `until cond(...)` part)
        self.line = line


class Simulation:
    def __init__(self, name, materials, operations):
        self.name = name
        self.materials = materials
        self.operations = operations


class DiagnosticError:
    def __init__(self, type_name, message, line=None):
        self.type = type_name
        self.message = message
        self.line = line

    def __repr__(self):
        loc = f" (line {self.line})" if self.line is not None else ""
        return f"[{self.type}]{loc} {self.message}"


class GESLSyntaxError(Exception):
    pass


# ----------------------------------------------------------------------
# Lexing helpers: paren/bracket-aware splitting
# ----------------------------------------------------------------------

def _strip_comments(text: str) -> str:
    """Remove `//` line comments. GESL scripts in this repository never
    use `//` inside a value, so a naive per-line cut is sufficient."""
    out_lines = []
    for line in text.splitlines():
        idx = line.find("//")
        out_lines.append(line if idx == -1 else line[:idx])
    return "\n".join(out_lines)


def _split_top_level(text: str, sep: str) -> List[str]:
    """Split `text` on `sep`, ignoring occurrences of `sep` nested inside
    (), [], or {}. Used for both the Materials list (comma-separated)
    and the Operations list (semicolon-separated), and for argument
    lists (comma-separated, but a `criteria=[a, b]` argument's internal
    comma must not split the outer argument list)."""
    parts = []
    depth = 0
    current = []
    for ch in text:
        if ch in "([{":
            depth += 1
            current.append(ch)
        elif ch in ")]}":
            depth -= 1
            current.append(ch)
        elif ch == sep and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    tail = "".join(current).strip()
    if tail:
        parts.append(tail)
    return [p.strip() for p in parts if p.strip()]


def _line_of(searchable_text: str, needle: str) -> Optional[int]:
    """Best-effort 1-based line number of the first line containing
    `needle`'s first token, for diagnostic messages. `searchable_text`
    must already have comments stripped (GESLParser passes self.text,
    not self.raw_text): searching the raw, comment-included text would
    let a descriptive header comment that happens to mention an
    operation name (e.g. "guarded: `apply_load`") shadow the real
    occurrence in the Operations block."""
    token = needle.strip().split("(")[0].split(":")[0].strip()
    if not token:
        return None
    for i, line in enumerate(searchable_text.splitlines(), start=1):
        if token in line:
            return i
    return None


# ----------------------------------------------------------------------
# Parser
# ----------------------------------------------------------------------

class GESLParser:
    """
    Parses the `Materials: ... Operations: ...` structure Listing 1
    defines: a comma-separated Materials block followed by a
    semicolon-separated Operations block, each OpCall optionally
    followed by `until cond(args)`.
    """

    def __init__(self, text: str):
        self.raw_text = text
        self.text = _strip_comments(text)

    def parse(self, filename: str = "simulation") -> Simulation:
        if "Materials:" not in self.text or "Operations:" not in self.text:
            raise GESLSyntaxError(
                "Expected a 'Materials:' block followed by an 'Operations:' "
                "block (Listing 1); found neither, so this does not look "
                "like a GESL script produced by this repository's grammar."
            )

        materials_part = self.text.split("Materials:", 1)[1]
        materials_text, operations_text = materials_part.split("Operations:", 1)

        materials = self._parse_materials(materials_text.strip())
        operations = self._parse_operations(operations_text.strip())
        return Simulation(filename, materials, operations)

    def _parse_materials(self, block: str) -> List[MaterialDecl]:
        materials = []
        for entry in _split_top_level(block, ","):
            if ":" not in entry:
                raise GESLSyntaxError(f"Malformed material declaration: '{entry}'")
            name, type_expr = entry.split(":", 1)
            name = name.strip()
            type_expr = type_expr.strip()
            if "(" in type_expr:
                type_name, params_str = type_expr.split("(", 1)
                params_str = params_str.rsplit(")", 1)[0]
                params = self._parse_param_list(params_str)
            else:
                type_name, params = type_expr, {}
            materials.append(MaterialDecl(
                name.strip(), type_name.strip(), params,
                line=_line_of(self.text, name),
            ))
        return materials

    def _parse_param_list(self, params_str: str) -> Dict[str, str]:
        params = {}
        for p in _split_top_level(params_str, ","):
            if "=" in p:
                k, v = p.split("=", 1)
                params[k.strip()] = v.strip()
            else:
                params[p.strip()] = None  # marker: resolve from vocabulary defaults
        return params

    def _parse_operations(self, block: str) -> List[OpCall]:
        operations = []
        for stmt in _split_top_level(block, ";"):
            stmt = " ".join(stmt.split())  # collapse the newline the `until`
            #                                 clause introduces onto one line
            operations.append(self._parse_op_call(stmt))
        return operations

    def _parse_op_call(self, stmt: str) -> OpCall:
        if " until " in stmt:
            call_part, trigger_part = stmt.split(" until ", 1)
        else:
            call_part, trigger_part = stmt, None

        name, args = self._parse_call(call_part.strip())
        trigger = None
        if trigger_part:
            t_name, t_args = self._parse_call(trigger_part.strip())
            trigger = OpCall(t_name, t_args, line=_line_of(self.text, t_name))

        return OpCall(name, args, trigger, line=_line_of(self.text, name))

    def _parse_call(self, text: str) -> Tuple[str, List[Tuple[Optional[str], str]]]:
        if "(" not in text or not text.endswith(")"):
            raise GESLSyntaxError(f"Malformed call: '{text}'")
        name, rest = text.split("(", 1)
        args_str = rest[:-1]  # drop trailing ')'
        args = []
        for a in _split_top_level(args_str, ","):
            if "=" in a and not a.strip().startswith("["):
                k, v = a.split("=", 1)
                args.append((k.strip(), v.strip()))
            else:
                args.append((None, a.strip()))
        return name.strip(), args


# ----------------------------------------------------------------------
# Semantic analyser (Algorithm 1)
# ----------------------------------------------------------------------

class SemanticAnalyzer:
    def __init__(self, vocab: DomainVocabulary):
        self.vocab = vocab
        self.errors: List[DiagnosticError] = []

    def check_simulation(self, sim: Simulation) -> bool:
        """Implements Algorithm 1 (Section 3.6): build Sigma, then
        type-check every OpCall (and its trigger, if any) against
        Delta. Returns True iff no diagnostics were raised."""
        sigma = self._build_symbol_table(sim.materials)

        for op in sim.operations:
            self._check_call(op, sigma)
            if op.trigger is not None:
                self._check_call(op.trigger, sigma, is_trigger=True)

        return len(self.errors) == 0

    def _build_symbol_table(self, materials: List[MaterialDecl]) -> Dict[str, str]:
        sigma: Dict[str, str] = {}
        for m in materials:
            if m.name in sigma:
                self._report("DuplicateIdentifier",
                              f"Material '{m.name}' is declared more than once.",
                              m.line)
                continue
            sigma[m.name] = m.type_name
        return sigma

    def _check_call(self, op: OpCall, sigma: Dict[str, str], is_trigger: bool = False):
        sig = self.vocab.get_signature(op.name)
        if sig is None:
            self._report("InvalidTrigger" if is_trigger else "UndefinedOperation",
                          f"'{op.name}' is not declared in the "
                          f"'{self.vocab.name}' vocabulary.",
                          op.line)
            return

        if len(op.args) != sig.arity:
            self._report("ArityMismatch",
                          f"'{op.name}' expects {sig.arity} argument(s), "
                          f"got {len(op.args)}.",
                          op.line)
            return

        # Match actual arguments to declared roles: keyword matches
        # first, then bind remaining bare arguments to the remaining
        # roles in declared order. A keyword that names no declared
        # role at all (e.g. a typo) is a distinct fault -- ParameterError
        # -- rather than silently falling back to positional binding.
        roles_by_name = {name: (kind, expected) for kind, name, expected in sig.roles}
        consumed_roles = set()
        bare_args = []

        for key, value in op.args:
            if key is None:
                bare_args.append(value)
            elif key in roles_by_name:
                kind, expected = roles_by_name[key]
                consumed_roles.add(key)
                self._check_role(op, key, kind, expected, value, sigma)
            else:
                self._report("ParameterError",
                              f"'{op.name}' has no parameter named '{key}' "
                              f"(declared parameters: "
                              f"{', '.join(n for _, n, _ in sig.roles)}).",
                              op.line)
                return

        remaining_roles = [r for r in sig.roles if r[1] not in consumed_roles]
        for (kind, name, expected), value in zip(remaining_roles, bare_args):
            self._check_role(op, name, kind, expected, value, sigma)

    def _check_role(self, op, role_name, kind, expected_type, value, sigma):
        if kind != "MAT":
            return  # PARAM roles are opaque, uninterpreted literals (Section 3.3)
        if value not in sigma:
            # KEY=VALUE resolved to something not declared as a material:
            # treated as a PARAM literal used in a MAT role, not an error
            # (Section 3.3's opaque-literal scoping choice).
            return
        actual_type = sigma[value]
        if not self.vocab.is_subtype(actual_type, expected_type):
            self._report(
                "TypeMismatch",
                f"'{op.name}' argument '{role_name}={value}': "
                f"'{value}' has type '{actual_type}', which is not a "
                f"subtype of the expected '{expected_type}'.",
                op.line,
            )

    def _report(self, err_type, msg, line=None):
        self.errors.append(DiagnosticError(err_type, msg, line))


# ----------------------------------------------------------------------
# Driver
# ----------------------------------------------------------------------

def analyze_file(file_path: str, vocab_name: str = "chemistry"
                  ) -> Tuple[bool, float, List[DiagnosticError]]:
    """Runs the full pipeline (read -> parse -> analyse) and returns
    (success, elapsed_seconds, diagnostics). Timing starts after the
    file is read, matching the RQ2 methodology (parsing + semantic
    analysis only, not file I/O)."""
    with open(file_path, "r") as f:
        content = f.read()

    vocab = DomainVocabulary(vocab_name)
    start = time.perf_counter()

    parser = GESLParser(content)
    ast = parser.parse(file_path)

    analyzer = SemanticAnalyzer(vocab)
    success = analyzer.check_simulation(ast)

    elapsed = time.perf_counter() - start
    return success, elapsed, analyzer.errors

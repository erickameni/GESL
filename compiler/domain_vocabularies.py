"""
Domain vocabularies for GESL.

We implement the structure Section 3.3 (Concrete Syntax) and Section 3.5
(Static Semantics) describe: a per-domain subtyping hierarchy, a
per-domain default-parameter table, and a per-domain operation-signature
environment (Delta). Each of the four vocabularies below defines
signatures for exactly the operations used in the corresponding
demonstration script under ../examples/ (titration.gesl for chemistry,
dissection.gesl for biology, pendulum.gesl for physics, bridge.gesl for
engineering), so that `python3 Main.py ../examples/<script>.gesl
<vocabulary>` succeeds end to end rather than only on hand-picked
snippets.

A signature is an ordered list of roles, each either:
  - ("MAT", role_name, expected_type)   a material-valued argument,
    checked against Sigma via the subtyping relation (Rule T-Op); or
  - ("PARAM", role_name, None)          an opaque, uninterpreted literal
    (Section 3.3): never type-checked, regardless of its concrete value.

A call argument is matched against a role either by keyword
(`role_name=value`) or, if the call passes the argument bare (no `=`),
by binding it to the next role that keyword matching has not already
consumed. This mirrors the grammar's `arg : MAT | KEY '=' VALUE`
production (grammar/GESL.g4): a bare argument is always a MAT reference;
a KEY=VALUE argument may resolve to either a MAT reference (if VALUE
names a declared material) or a PARAM literal (otherwise), decided at
check time against Sigma rather than declared statically per role. We
therefore also accept a KEY=VALUE argument against a declared MAT role
even when VALUE turns out not to be in Sigma: SemanticAnalyzer treats
that case as a PARAM literal used where a MAT was declared, which we
do not flag as an error in this reference implementation, consistent
with Section 3.3's note that literal parameter values are deliberately
left unchecked rather than range- or unit-verified.
"""


class OperationSignature:
    def __init__(self, return_type, roles):
        self.return_type = return_type  # 'void' or a TYPE_MAT name
        self.roles = roles              # ordered list of (kind, name, type_or_None)

    @property
    def arity(self):
        return len(self.roles)


class DomainVocabulary:
    """
    One instance per domain (chemistry, biology, physics, engineering).
    All four are kept structurally parallel by construction: same
    constituent parts (supertypes, defaults, signatures), populated with
    different content, per the domain-independence property Section 6.5
    checks (Delta_Grammar = Delta_TypeRules = Delta_CompilerCore = 0
    across vocabularies).
    """

    def __init__(self, name):
        self.name = name
        self._supertypes = {}   # child type -> parent type
        self._signatures = {}   # operation name -> OperationSignature
        self._defaults = {}     # TYPE_MAT -> {param_name: default_value}
        self._init_vocabulary()

    # ------------------------------------------------------------------
    # Vocabulary content
    # ------------------------------------------------------------------

    def _init_vocabulary(self):
        if self.name == "chemistry":
            self._init_chemistry()
        elif self.name == "biology":
            self._init_biology()
        elif self.name == "physics":
            self._init_physics()
        elif self.name == "engineering":
            self._init_engineering()
        else:
            raise ValueError(
                f"Unknown domain vocabulary '{self.name}'. "
                "Expected one of: chemistry, biology, physics, engineering."
            )

    def _init_chemistry(self):
        # Materials declared in examples/titration.gesl:
        #   HCl:acid, NaOH:base, phenolphthalein:indicator,
        #   burette:measuring_tool, erlenmeyer:glassware
        self._supertypes = {
            "acid": "reagent",
            "base": "reagent",
            "indicator": "reagent",
        }
        self._defaults = {
            "measuring_tool": {"precision": "0.1mL"},
        }
        self._signatures = {
            "transfer": OperationSignature("void", [
                ("PARAM", "volume", None),
                ("MAT", "source", "reagent"),
                ("MAT", "target", "glassware"),
            ]),
            "add_drop": OperationSignature("void", [
                ("PARAM", "quantity", None),
                ("MAT", "substance", "reagent"),
                ("MAT", "target", "glassware"),
            ]),
            "fill": OperationSignature("void", [
                ("MAT", "container", "measuring_tool"),
                ("MAT", "substance", "reagent"),
            ]),
            "titrate": OperationSignature("void", [
                ("MAT", "titrant", "reagent"),
                ("MAT", "target", "glassware"),
            ]),
            "record_volume": OperationSignature("void", [
                ("MAT", "tool", "measuring_tool"),
            ]),
            "calculate_concentration": OperationSignature("float", [
                ("MAT", "substance", "reagent"),
            ]),
            # Trigger predicate for titrate's `until` clause. We look
            # trigger predicates up in the same signature table as
            # ordinary operations, for simplicity; Boolean is a
            # meta-level runtime value here (see the manuscript's note
            # on Delta's codomain), not a checked GESL return type, so
            # its declared return_type is nominal and not enforced.
            "visual_change": OperationSignature("bool", [
                ("PARAM", "color", None),
            ]),
        }

    def _init_biology(self):
        # Materials declared in examples/dissection.gesl:
        #   specimen:organ, scalpel:cutting_tool, dissection_tray:platform,
        #   reference_model:organ, rubric:measuring_tool
        self._supertypes = {}
        self._defaults = {}
        self._signatures = {
            "position": OperationSignature("void", [
                ("MAT", "specimen", "organ"),
                ("MAT", "surface", "platform"),
            ]),
            "secure": OperationSignature("void", [
                ("MAT", "specimen", "organ"),
                ("MAT", "surface", "platform"),
            ]),
            "incise": OperationSignature("void", [
                ("MAT", "tool", "cutting_tool"),
                ("MAT", "specimen", "organ"),
            ]),
            "expose": OperationSignature("bool", [
                ("MAT", "specimen", "organ"),
                ("PARAM", "target", None),
            ]),
            "identify": OperationSignature("void", [
                ("MAT", "specimen", "organ"),
                ("PARAM", "structure", None),
            ]),
            "compare": OperationSignature("void", [
                ("MAT", "specimen", "organ"),
                ("MAT", "reference", "organ"),
                ("PARAM", "criteria", None),
            ]),
            "evaluate_student": OperationSignature("float", [
                ("MAT", "specimen", "organ"),
                ("PARAM", "criteria", None),
                ("PARAM", "max_score", None),
            ]),
            "record_observations": OperationSignature("void", [
                ("MAT", "specimen", "organ"),
                ("MAT", "tool", "measuring_tool"),
            ]),
        }

    def _init_physics(self):
        # Materials declared in examples/pendulum.gesl:
        #   pendulum_bob:mass, string_support:fixation_tool,
        #   stopwatch:measuring_tool, protractor:measuring_tool
        self._supertypes = {}
        self._defaults = {
            "mass": {"damping": "0.05"},
        }
        self._signatures = {
            "set_angle": OperationSignature("void", [
                ("MAT", "tool", "measuring_tool"),
                ("MAT", "target", "mass"),
                ("PARAM", "angle", None),
            ]),
            "release": OperationSignature("void", [
                ("MAT", "target", "mass"),
            ]),
            "oscillation_complete": OperationSignature("bool", [
                ("PARAM", "count", None),
            ]),
            "record_time": OperationSignature("void", [
                ("MAT", "tool", "measuring_tool"),
            ]),
            "calculate_period": OperationSignature("float", [
                ("MAT", "target", "mass"),
                ("MAT", "tool", "measuring_tool"),
            ]),
        }

    def _init_engineering(self):
        # Materials declared in examples/bridge.gesl:
        #   bridge_model:structure, load_cell:sensor,
        #   weight_set:mass, strain_gauge:sensor
        self._supertypes = {}
        self._defaults = {}
        self._signatures = {
            "mount": OperationSignature("void", [
                ("MAT", "model", "structure"),
                ("MAT", "sensor", "sensor"),
            ]),
            "apply_load": OperationSignature("void", [
                ("MAT", "load", "mass"),
                ("MAT", "target", "structure"),
                ("PARAM", "increment", None),
            ]),
            "deflection_exceeds": OperationSignature("bool", [
                ("MAT", "sensor", "sensor"),
                ("PARAM", "limit", None),
            ]),
            "measure": OperationSignature("float", [
                ("MAT", "sensor", "sensor"),
            ]),
            "record_failure_point": OperationSignature("void", [
                ("MAT", "model", "structure"),
                ("MAT", "sensor", "sensor"),
            ]),
        }

    # ------------------------------------------------------------------
    # Queries used by SemanticAnalyzer (compiler/gesl_analyzer.py)
    # ------------------------------------------------------------------

    def get_supertype(self, type_name):
        return self._supertypes.get(type_name)

    def is_subtype(self, child_type, parent_type):
        """Definition 4 (Subtyping): reflexive-transitive closure of the
        declared child->parent edges."""
        if child_type == parent_type:
            return True
        current = child_type
        visited = set()
        while current in self._supertypes:
            if current in visited:
                raise ValueError(f"Cyclic subtype chain detected: {visited}")
            visited.add(current)
            current = self._supertypes[current]
            if current == parent_type:
                return True
        return False

    def get_signature(self, op_name):
        return self._signatures.get(op_name)

    def get_defaults(self, type_name):
        return self._defaults.get(type_name, {})

    def validate_acyclic(self):
        """Definition 1 (well-formed vocabulary): the subtype relation
        must be acyclic."""
        for type_name in self._supertypes:
            visited = set()
            current = type_name
            while current:
                if current in visited:
                    return False
                visited.add(current)
                current = self._supertypes.get(current)
        return True

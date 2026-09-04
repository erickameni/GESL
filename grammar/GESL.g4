// GESL.g4 — structural grammar with domain-vocabulary support
//
// We implement the structural definition Section 3.3 and Appendix A
// describe: a `Materials:` block followed by an `Operations:` block
// (Listing 1's axiom, Simulation -> Materials . Operations, where the
// "." is EBNF concatenation notation, not a literal token -- there is
// no punctuation between the two blocks in concrete syntax, as
// ../examples/titration.gesl and the manuscript's own Listing 3 show).
//
// On rule count: the manuscript cites 256 production rules. Most of
// these, in the grammar we actually used to produce the paper's
// results, are per-domain-vocabulary lexical token lists (numeric
// units, colour names, and the concrete TYPE_MAT/OP identifiers for
// each of the four demonstration domains). Below, domain entities are
// instead captured by the generic ID token, so this file stays short
// and readable while remaining faithful to the structural rules; the
// unit and colour lexical lists are still spelled out explicitly,
// since Sections 2.5, 3.3, and 5.1-5.4 name them directly.
//
// On MAT/TYPE_MAT/OP/KEY: these four categories are lexically
// identical (`[a-z_][a-zA-Z_0-9]*`) and are distinguished only by
// their position in the grammar (e.g. the same identifier token can be
// a Material name in one production and an Operation name in another),
// not by any lexical marker. We therefore define exactly one lexer
// token, ID, and four parser-level wrapper rules (mat, typeMat, op,
// key) that each just consume one ID -- declaring MAT/TYPE_MAT/OP/KEY
// as four separate *lexer* rules over the same pattern would be an
// ANTLR4 lexer ambiguity (the lexer resolves same-length matches by
// declaration order, so only the first-declared rule would ever be
// produced; the other three would silently never appear as their own
// token type).

grammar GESL;

// --- Parser rules ---

simulation
    : materialsBlock operationsBlock EOF
    ;

materialsBlock
    : 'Materials' ':' materialDecl (',' materialDecl)*
    ;

materialDecl
    : mat ':' typeExpr
    ;

typeExpr
    : typeMat ('(' paramList ')')?
    ;

paramList
    : param (',' param)*
    ;

param
    : key '=' VALUE      # explicitParam
    | key                 # defaultedParam
    ;

operationsBlock
    : 'Operations' ':' opCall (';' opCall)*
    ;

opCall
    : op '(' argList? ')' trigger?
    ;

argList
    : arg (',' arg)*
    ;

// A bare argument is always a material reference (Section 3.3); a
// key=value argument may resolve to either a material reference or an
// opaque literal, decided at semantic-analysis time against Sigma
// (../compiler/gesl_analyzer.py's SemanticAnalyzer._check_role), not
// declared statically here. A key=[...] argument (e.g.
// criteria=[chamber_count, valve_position] in examples/dissection.gesl)
// is always an opaque literal list, never a material reference.
arg
    : mat
    | key '=' VALUE
    | key '=' '[' idList ']'
    ;

trigger
    : 'until' op '(' argList? ')'
    ;

// --- Vocabulary declarations (domain-independent structure) ---
//
// typeDecl and opSignature describe the concrete syntax a domain
// vocabulary itself would use, were it authored as GESL text rather
// than supplied externally (Section 3.3's "External Domain
// Vocabularies" design; in this repository, domain_vocabularies.py
// plays that role instead, in Python rather than GESL). Neither rule
// is reachable from `simulation`: an ordinary script never declares
// vocabulary, it only uses one.

typeDecl
    : 'kind' typeMat (':' typeMat)?
    ;

opSignature
    : op ':' typeMatSeq '->' (returnType | 'void')
    ;

typeMatSeq
    : typeMat ('x' typeMat)*
    ;

returnType
    : typeMat
    ;

// --- compare(...) and evaluate_student(...), illustrated ---
//
// Unlike typeDecl/opSignature above, `compare` and `evaluate_student`
// are ordinary operations that appear directly in a script's
// Operations block (Section 5.2's Evaluation class), so -- unlike
// vocabulary declarations -- they ARE reachable from `simulation`, but
// through the generic `opCall` rule already: `compare` and
// `evaluate_student` are just two more OP identifiers, and their
// arguments parse through the generic `argList`/`arg` rules above
// (including the key=[...] list-value alternative we added for
// `criteria=[...]`). The two rules below are not separately invoked
// anywhere; we keep them only as executable documentation of that
// call shape, matching how Section 5.2 presents it in prose.

comparison
    : 'compare' '(' mat ',' mat (',' 'criteria' '=' '[' idList ']')? ')'
    ;

evaluation
    : 'evaluate_student' '(' mat
        (',' 'criteria' '=' '[' idList ']')?
        (',' 'max_score' '=' NUMBER)? ')'
    ;

idList
    : ID (',' ID)*
    ;

// --- Positional wrappers around the single identifier token (see the
//     header note on why MAT/TYPE_MAT/OP/KEY are not separate lexer
//     rules) ---

mat      : ID ;
typeMat  : ID ;
op       : ID ;
key      : ID ;

// --- Lexer rules ---

VALUE     : NUMBER UNIT? | STRING | ID | COLOR ;

NUMBER    : [0-9]+ ('.' [0-9]+)? ;

// --- Domain-vocabulary lexical lists ---
// Sections 2.5, 3.3, and 5.1-5.4 name these units and colours directly;
// we spell them out as explicit alternatives rather than a generic
// "unit-like suffix" pattern, so an unrecognised unit is a lexer error
// rather than silently accepted.

UNIT      : 'mL' | 'M' | 'mm' | 'cm' | 'L'          // volume/length (chemistry/engineering)
          | 'g' | 'kg' | 'mg'                        // mass
          | 'deg' | 'rad'                             // angle (physics)
          | 's' | 'ms' | 'min' | 'h'                  // time
          | 'm/s' | 'km/h' | 'km'                     // speed/distance
          | 'N' | 'kN' | 'Pa' | 'kPa' | 'MPa'        // force/pressure (engineering)
          | 'Hz' | 'kHz'                              // frequency
          | 'degC' | 'K'                              // temperature
          ;

COLOR     : 'red' | 'green' | 'blue' | 'yellow'
          | 'black' | 'white' | 'clear' | 'pink'
          ;

STRING    : '"' .*? '"' ;

// Catch-all identifier: every Material, Type, Operation, and parameter
// key name is one of these; see the header note on why MAT/TYPE_MAT/OP/
// KEY wrap this single token rather than each declaring their own.
ID        : [a-zA-Z_][a-zA-Z_0-9]* ;

WS           : [ \t\r\n]+ -> skip ;
COMMENT      : '/*' .*? '*/' -> skip ;
LINE_COMMENT : '//' ~[\r\n]* -> skip ;

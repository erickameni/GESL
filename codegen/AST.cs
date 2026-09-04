using System.Collections.Generic;

namespace GESL.AST
{
    /// <summary>
    /// Minimal AST node definitions for the C#/Unity code-generation
    /// pipeline (../codegen/CodeGenerator.cs). These mirror the AST
    /// structure Section 4.1 describes (post CST-to-AST normalisation)
    /// closely enough for CodeGenerator.cs to compile and run against a
    /// hand-built or externally-parsed AST, but they are not generated
    /// by an ANTLR4 parser here: the ANTLR4 grammar and its generated
    /// parser/visitor are grammar/GESL.g4 and the ANTLR4 toolchain
    /// itself (not checked into this repository as generated code,
    /// since ANTLR4 regenerates the parser from the grammar at build
    /// time rather than shipping it as source).
    /// </summary>
    public class SimulationNode
    {
        public string Name;
        public List<MaterialNode> Materials = new List<MaterialNode>();
        public List<OperationNode> Operations = new List<OperationNode>();
    }

    public class MaterialNode
    {
        public string Name;
        public string Type; // TYPE_MAT, looked up in UnityTypeMapper
        public Dictionary<string, string> Parameters = new Dictionary<string, string>();
    }

    public class OperationNode
    {
        public string Name;
        public List<string> Arguments = new List<string>(); // raw argument strings, for TraceLogger
        public List<ActionNode> Actions = new List<ActionNode>(); // the exec-time effects to emit

        public bool HasTrigger;
        public string TriggerName;       // the guard predicate's name (e.g. "visual_change")
        public string TriggerCondition;  // a C#-expression string evaluating that predicate

        public OperationNode(string name, bool hasTrigger = false)
        {
            Name = name;
            HasTrigger = hasTrigger;
        }
    }

    /// <summary>
    /// One effect within an OpCall's body: a single Unity method call on
    /// a Material's mapped component, e.g. "erlenmeyer.Titrate(NaOH)".
    /// </summary>
    public class ActionNode
    {
        public string TargetName;          // the Material identifier, e.g. "erlenmeyer"
        public string TargetMaterialType;  // its declared TYPE_MAT, e.g. "glassware"
        public string MethodName;          // the Unity-side method to call
        public string Parameters;          // pre-formatted C# argument list
    }
}

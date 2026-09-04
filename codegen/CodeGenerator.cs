using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using GESL.AST; // the AST types this code generator consumes, shared with ../compiler/

namespace GESL.CodeGen
{
    /// <summary>
    /// Main code generation entry point.
    /// Maps a GESL AST onto C#/Unity constructs, following Table 4.
    /// </summary>
    public class CodeGenerator
    {
        private readonly string _outputDirectory;
        private readonly UnityTypeMapper _typeMapper;

        public CodeGenerator(string outputDirectory)
        {
            _outputDirectory = outputDirectory;
            _typeMapper = new UnityTypeMapper();
            Directory.CreateDirectory(_outputDirectory);
        }

        public void Generate(SimulationNode simulation)
        {
            // Table 4, row "Simulation" -> Sequencer MonoBehaviour.
            GenerateSequencer(simulation);

            // Table 4, rows "Operation (untriggered/guarded)" -> method/coroutine.
            foreach (var op in simulation.Operations)
            {
                GenerateOperation(op);
            }

            // Table 4, row "Material" -> Unity component reference.
            GenerateMaterialBindings(simulation.Materials);
        }

        private void GenerateSequencer(SimulationNode simulation)
        {
            var sb = new StringBuilder();
            sb.AppendLine("using UnityEngine;");
            sb.AppendLine("using System.Collections;");
            sb.AppendLine();
            sb.AppendLine($"public class {simulation.Name}Sequencer : MonoBehaviour");
            sb.AppendLine("{");
            sb.AppendLine("    void Start()");
            sb.AppendLine("    {");

            // Table 4, row 1: untriggered OpCall -> plain method call.
            // Table 4, row 2: guarded OpCall -> coroutine, started here.
            foreach (var op in simulation.Operations)
            {
                sb.AppendLine(op.HasTrigger
                    ? $"        StartCoroutine({op.Name}());"
                    : $"        {op.Name}();");
            }

            sb.AppendLine("    }");
            sb.AppendLine("}");

            File.WriteAllText(Path.Combine(_outputDirectory, $"{simulation.Name}Sequencer.cs"), sb.ToString());
        }

        private void GenerateOperation(OperationNode op)
        {
            // Inject exec calls (Definition 7's 'exec') for every action
            // in the OpCall's body, mapping each Material argument to its
            // Unity component type via the same lookup GenerateMaterialBindings
            // uses, so a missing mapping fails at generation time (Proposition 4)
            // rather than silently at runtime.
            var bodyBuilder = new StringBuilder();
            foreach (var action in op.Actions)
            {
                _typeMapper.GetUnityType(action.TargetMaterialType); // validates the mapping exists
                bodyBuilder.AppendLine($"            {action.TargetName}.{action.MethodName}({action.Parameters});");
            }

            string argumentsString = string.Join(", ", op.Arguments.Select(a => $"\"{a}\""));

            string template = op.HasTrigger ? Templates.GuardedOperation : Templates.UntriggeredOperation;
            string code = template
                .Replace("{{Name}}", op.Name)
                .Replace("{{ArgumentsString}}", argumentsString)
                .Replace("{{Body}}", bodyBuilder.ToString());

            if (op.HasTrigger)
            {
                code = code
                    .Replace("{{Condition}}", op.TriggerCondition)
                    .Replace("{{ConditionName}}", op.TriggerName);
            }

            File.WriteAllText(Path.Combine(_outputDirectory, $"{op.Name}.cs"), code);
        }

        private void GenerateMaterialBindings(List<MaterialNode> materials)
        {
            // Every GESL type used by a Material declaration must map to
            // a Unity component (soundness of the generated mapping,
            // Proposition 4); we fail fast here, at generation time, if
            // UnityTypeMapper has no entry for a declared type, rather
            // than deferring the failure to a runtime null-reference.
            var sb = new StringBuilder();
            sb.AppendLine("// Unity component mapping configuration, generated from Table 4.");
            foreach (var mat in materials)
            {
                string unityType = _typeMapper.GetUnityType(mat.Type);
                sb.AppendLine($"// {mat.Name} : {mat.Type} -> {unityType}");
            }
            File.WriteAllText(Path.Combine(_outputDirectory, "MaterialBindings.config"), sb.ToString());
        }
    }
}

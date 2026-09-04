using System.Collections.Generic;

namespace GESL.CodeGen
{
    /// <summary>
    /// Maps a GESL domain-vocabulary type to the Unity component class
    /// that represents it at runtime. Every Material type actually
    /// declared by the four demonstration scripts under ../examples/ has
    /// an entry here, keeping this mapper in step with
    /// ../compiler/domain_vocabularies.py's Python vocabulary (the two
    /// are independent implementations of the same Delta/Sigma
    /// information -- one for the reference analyser, one for code
    /// generation -- so we keep them manually synchronised rather than
    /// generating one from the other).
    /// </summary>
    public class UnityTypeMapper
    {
        private readonly Dictionary<string, string> _mapping;

        public UnityTypeMapper()
        {
            _mapping = new Dictionary<string, string>
            {
                // Chemistry (examples/titration.gesl)
                { "acid", "ReagentComponent" },
                { "base", "ReagentComponent" },
                { "indicator", "ReagentComponent" },
                { "measuring_tool", "MeasuringToolComponent" },
                { "glassware", "GlasswareComponent" },

                // Biology (examples/dissection.gesl)
                { "organ", "OrganComponent" },
                { "cutting_tool", "CuttingToolComponent" },
                { "platform", "PlatformComponent" },

                // Physics (examples/pendulum.gesl)
                { "mass", "MassComponent" },
                { "fixation_tool", "FixationToolComponent" },

                // Engineering (examples/bridge.gesl)
                { "structure", "StructureComponent" },
                { "sensor", "SensorComponent" },
            };
        }

        /// <summary>
        /// Returns the Unity component class name for a given GESL type.
        /// Throws if the type is not found, so a vocabulary extension
        /// that adds a new Material type without a corresponding Unity
        /// component fails at code-generation time (Proposition 4:
        /// soundness of the generated mapping) rather than at runtime.
        /// </summary>
        public string GetUnityType(string geslType)
        {
            if (_mapping.TryGetValue(geslType, out string unityType))
            {
                return unityType;
            }
            throw new System.InvalidOperationException(
                $"No Unity component mapping for GESL type '{geslType}'. "
                + "Add an entry to UnityTypeMapper before generating code "
                + "that declares a Material of this type.");
        }
    }
}

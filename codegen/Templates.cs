using System.Collections;
using UnityEngine;
using GESL.Validation; // TraceLogger, for Theorem 4 instrumentation

namespace GESL.CodeGen
{
    /// <summary>
    /// C# Code Templates.
    /// Implements the logic defined in Table 4, Listing 2, and Theorem 4 trace validation.
    /// </summary>
    public static class Templates
    {
        /// <summary>
        /// Template for untriggered operations (Table 4, Row 1).
        /// Maps directly to Rule E-Op in the operational semantics.
        /// Includes instrumentation for Theorem 4 (Logging exec).
        /// </summary>
        public static readonly string UntriggeredOperation = @"
public void {{Name}}()
{
    // Log exec invocation for Theorem 4 trace validation
    TraceLogger.Instance.LogExec(""{{Name}}"", new string[] { {{ArgumentsString}} });

    // exec(op, m̄, σ) - Immediate execution body
{{Body}}
}";

        /// <summary>
        /// Template for guarded operations (Table 4, Row 2).
        /// Implements the 'repeated-execution' reading of 'until' (Rule E-Wait/E-Trigger).
        /// Matches Listing 2 in the manuscript.
        /// Includes instrumentation for Theorem 4 (Logging holds and exec).
        /// The 'yield return null' corresponds to Definition 8 (Frame-update correspondence).
        /// </summary>
        public static readonly string GuardedOperation = @"
public IEnumerator {{Name}}()
{
    bool _conditionResult;

    // Loop implementing Rule E-Wait (repeated execution until condition holds)
    while (true)
    {
        // Evaluate holds(cond, m̄′, σ)
        _conditionResult = {{Condition}}();

        // Log holds evaluation (Theorem 4 correspondence)
        TraceLogger.Instance.LogHolds(""{{ConditionName}}"", new string[] { {{ArgumentsString}} }, _conditionResult);

        if (_conditionResult)
        {
            // Rule E-Trigger: Guard satisfied, stop loop
            break;
        }
        else
        {
            // Rule E-Wait: Guard false, execute body and wait
            
            // Log exec invocation (Theorem 4 correspondence)
            TraceLogger.Instance.LogExec(""{{Name}}"", new string[] { {{ArgumentsString}} });

            // exec(op, m̄, σ)
{{Body}}

            // Wait one frame: Unity's equivalent of one abstract step
            // Validates Theorem 4's frame-update correspondence assumption
            yield return null; 
        }
    }
}";
    }
}
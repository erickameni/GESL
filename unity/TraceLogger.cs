using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

namespace GESL.Validation
{
    /// <summary>
    /// TraceLogger Component
    /// 
    /// This Unity component is responsible for logging execution traces for Theorem 4 validation.
    /// It captures every 'exec' invocation and 'holds' evaluation performed by the generated
    /// GESL simulation code and outputs them to a JSON file compatible with 
    /// '../evaluation/compare_traces.py'.
    /// 
    /// Usage:
    /// 1. Attach this script to the RuntimeController GameObject in the Unity scene.
    /// 2. Ensure the generated operation code (from ../codegen/) calls:
    ///    - TraceLogger.Instance.LogExec(opName, args);
    ///    - TraceLogger.Instance.LogHolds(condName, args, result);
    /// </summary>
    public class TraceLogger : MonoBehaviour
    {
        public static TraceLogger Instance { get; private set; }

        // Buffer for trace entries
        private List<TraceEntry> _traces = new List<TraceEntry>();
        private int _currentStep = 0;
        
        // Output path relative to the project root (assumed to be the repo root)
        private string _outputFilePath;

        private void Awake()
        {
            // Singleton pattern setup
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
            DontDestroyOnLoad(gameObject);

            // Set output path: ../../data/trace/unity_runtime_trace.json
            // This assumes the Unity project is at ./unity/ and data is at ./data/
            string repoRoot = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
            string traceDir = Path.Combine(repoRoot, "data", "trace");
            
            Directory.CreateDirectory(traceDir);
            _outputFilePath = Path.Combine(traceDir, "unity_runtime_trace.json");

            Debug.Log($"[TraceLogger] Initialized. Output will be written to: {_outputFilePath}");
        }

        /// <summary>
        /// Logs an 'exec' event (Rule E-Op or Rule E-Wait body execution).
        /// Called by generated Operation methods.
        /// </summary>
        public void LogExec(string operationName, params string[] arguments)
        {
            if (Instance == null) return;

            _traces.Add(new TraceEntry
            {
                step_id = _currentStep++,
                type = "exec",
                op = operationName,
                args = arguments,
                result = null // Execs produce state changes, not boolean results in the trace model
            });
        }

        /// <summary>
        /// Logs a 'holds' event (Rule E-Wait guard or Rule E-Trigger check).
        /// Called by the generated condition checks in guarded operations.
        /// </summary>
        public void LogHolds(string conditionName, string[] arguments, bool result)
        {
            if (Instance == null) return;

            _traces.Add(new TraceEntry
            {
                step_id = _currentStep++,
                type = "holds",
                op = conditionName,
                args = arguments,
                result = result
            });
        }

        /// <summary>
        /// Writes the accumulated traces to a JSON file when the application quits.
        /// </summary>
        private void OnApplicationQuit()
        {
            SerializeAndSave();
        }

        /// <summary>
        /// Manual save method (e.g., if simulation ends before app quit).
        /// </summary>
        public void SaveTrace()
        {
            SerializeAndSave();
        }

        private void SerializeAndSave()
        {
            if (_traces.Count == 0)
            {
                Debug.LogWarning("[TraceLogger] No traces collected to save.");
                return;
            }

            // Manually building JSON to ensure compatibility with Python's json module
            // and to avoid Unity's JsonUtility limitations with lists.
            StringBuilder sb = new StringBuilder();
            sb.Append("[\n");

            for (int i = 0; i < _traces.Count; i++)
            {
                string entryJson = ConvertToJsonString(_traces[i]);
                sb.Append(entryJson);
                
                if (i < _traces.Count - 1)
                {
                    sb.Append(",\n");
                }
            }

            sb.Append("\n]");

            File.WriteAllText(_outputFilePath, sb.ToString());
            Debug.Log($"[TraceLogger] Trace saved successfully to {_outputFilePath}");
            Debug.Log($"[TraceLogger] Total steps logged: {_traces.Count}");
        }

        private string ConvertToJsonString(TraceEntry entry)
        {
            // Construct JSON string manually to handle the 'result' (null vs bool) and arrays cleanly
            string argsStr = string.Join(", ", Array.ConvertAll(entry.args, arg => $"\"{arg}\""));
            string resultStr = entry.result.HasValue ? entry.result.Value.ToString().ToLower() : "null";

            return $"  {{ \"step_id\": {entry.step_id}, \"type\": \"{entry.type}\", \"op\": \"{entry.op}\", \"args\": [{argsStr}], \"result\": {resultStr} }}";
        }

        [Serializable]
        private class TraceEntry
        {
            public int step_id;
            public string type;   // "exec" or "holds"
            public string op;     // The name of the operation or condition
            public string[] args; // List of material arguments
            public bool? result;  // true/false for holds, null for exec
        }
    }
}
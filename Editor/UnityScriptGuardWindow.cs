#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace OnTechnologyCo.ScriptGuard
{
    public class UnityScriptGuardWindow : EditorWindow
    {
        private struct Finding
        {
            public string Severity;
            public string Rule;
            public string AssetPath;
            public string Message;
        }

        private readonly List<Finding> _findings = new List<Finding>();
        private Vector2 _scroll;
        private int _filesScanned;

        [MenuItem("Tools/OnTechnologyCo/ScriptGuard Preflight")]
        public static void ShowWindow()
        {
            var win = GetWindow<UnityScriptGuardWindow>("ScriptGuard");
            win.minSize = new Vector2(460, 360);
        }

        private void OnGUI()
        {
            EditorGUILayout.Space(6);
            EditorGUILayout.LabelField("Unity ScriptGuard & Build Hygiene (v1.0.0)", EditorStyles.boldLabel);
            if (GUILayout.Button("Scan Assets/ C# Scripts & Prefabs", GUILayout.Height(30)))
            {
                RunScan();
            }

            EditorGUILayout.HelpBox(
                $"Scanned {_filesScanned} file(s) · {_findings.Count} finding(s).",
                _findings.Count == 0 ? MessageType.Info : MessageType.Warning
            );

            _scroll = EditorGUILayout.BeginScrollView(_scroll);
            foreach (var f in _findings)
            {
                EditorGUILayout.BeginHorizontal(EditorStyles.helpBox);
                EditorGUILayout.LabelField($"[{f.Severity}] {f.Rule}: {f.Message}", EditorStyles.wordWrappedLabel);
                if (GUILayout.Button("Ping", GUILayout.Width(52)))
                {
                    var obj = AssetDatabase.LoadMainAssetAtPath(f.AssetPath);
                    if (obj != null) EditorGUIUtility.PingObject(obj);
                }
                EditorGUILayout.EndHorizontal();
            }
            EditorGUILayout.EndScrollView();
        }

        private void RunScan()
        {
            _findings.Clear();
            _filesScanned = 0;

            string[] csGuids = AssetDatabase.FindAssets("t:MonoScript", new[] { "Assets" });
            foreach (string guid in csGuids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (!path.EndsWith(".cs", StringComparison.OrdinalIgnoreCase)) continue;
                _filesScanned++;
                string src = File.ReadAllText(path);

                if (Regex.IsMatch(src, @"\bFindObjectOfType\b|\bFindObjectsOfType\b"))
                    _findings.Add(new Finding { Severity = "HIGH", Rule = "UNITY6_FIND_DEPRECATED", AssetPath = path, Message = $"{path}: Replace FindObjectOfType with FindFirstObjectByType." });

                if (Regex.IsMatch(src, @"\.velocity\s*="))
                    _findings.Add(new Finding { Severity = "HIGH", Rule = "UNITY6_LINEAR_VELOCITY", AssetPath = path, Message = $"{path}: Rigidbody.velocity is deprecated in Unity 6 (use linearVelocity)." });

                if (Regex.IsMatch(src, @"void\s+(?:Fixed|Late)?Update\s*\([^)]*\)\s*\{[^}]*(?:GameObject\.Find|GetComponent<|Camera\.main)"))
                    _findings.Add(new Finding { Severity = "HIGH", Rule = "UPDATE_HOTSPOT", AssetPath = path, Message = $"{path}: Expensive Find/GetComponent/Camera.main inside Update() loop." });

                if (Regex.IsMatch(src, @"yield\s+return\s+new\s+WaitForSeconds\s*\("))
                    _findings.Add(new Finding { Severity = "MEDIUM", Rule = "COROUTINE_GC_ALLOC", AssetPath = path, Message = $"{path}: Cache WaitForSeconds outside coroutine loop to avoid GC." });

                if (Regex.IsMatch(src, @"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35})\b"))
                    _findings.Add(new Finding { Severity = "CRITICAL", Rule = "HARDCODED_SECRET", AssetPath = path, Message = $"{path}: Hardcoded API key exposed in client build!" });
            }

            string[] prefabGuids = AssetDatabase.FindAssets("t:Prefab", new[] { "Assets" });
            foreach (string guid in prefabGuids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                _filesScanned++;
                string yaml = File.ReadAllText(path);
                if (yaml.Contains("m_Script: {fileID: 0}"))
                    _findings.Add(new Finding { Severity = "CRITICAL", Rule = "MISSING_PREFAB_SCRIPT", AssetPath = path, Message = $"{path}: Contains Missing (MonoScript) reference." });
            }
        }
    }
}
#endif

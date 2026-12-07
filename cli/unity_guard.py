#!/usr/bin/env python3
"""Zero-dependency Unity 6 C# & Prefab/Scene YAML preflight security & performance scanner."""

from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any, Dict, List

UPDATE_BLOCK_RE = re.compile(r"void\s+(?:Fixed|Late)?Update\s*\([^)]*\)\s*\{([\s\S]{0,1500}?)\}", re.MULTILINE)


def scan_csharp_source(source: str, filename: str = "PlayerController.cs") -> Dict[str, Any]:
    text = str(source or "")
    findings: List[Dict[str, Any]] = []
    penalty = 0

    def add(rule: str, severity: str, weight: int, message: str, fix: str) -> None:
        nonlocal penalty
        penalty += weight
        findings.append({"file": filename, "rule": rule, "severity": severity, "message": message, "fix": fix})

    # 1. Hardcoded API keys / secrets in client C#
    if re.search(r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16})\b", text):
        add(
            "HARDCODED_SECRET_CS",
            "CRITICAL",
            30,
            "Hardcoded API key or cloud credential detected in Unity C# script (easily extracted from APK/IPA).",
            "Move secrets to a backend proxy or server-side auth token.",
        )

    # 2. Unity 6 deprecated Rigidbody.velocity
    if re.search(r"\b(?:rb|rigidbody|body|_rb)\w*\.velocity\b", text, re.IGNORECASE):
        add(
            "UNITY6_RIGIDBODY_VELOCITY",
            "HIGH",
            15,
            "`Rigidbody.velocity` is deprecated in Unity 6.",
            "Replace `.velocity` with `.linearVelocity`.",
        )

    # 3. Unity 6 deprecated FindObjectOfType / FindObjectsOfType
    if re.search(r"\bFindObjects?OfType\b", text):
        add(
            "UNITY6_FIND_OBJECT_DEPRECATED",
            "HIGH",
            15,
            "`FindObjectOfType` / `FindObjectsOfType` is obsolete in Unity 6.",
            "Use `FindFirstObjectByType<T>()` or `FindObjectsByType<T>(FindObjectsSortMode.None)`.",
        )

    # 4-6. Update() / FixedUpdate() / LateUpdate() frame-drop & GC hotspots
    for m in UPDATE_BLOCK_RE.finditer(text):
        body = m.group(1)
        if re.search(r"\b(?:GameObject\.Find|FindWithTag|FindGameObjects?WithTag)\s*\(", body):
            add(
                "UPDATE_FIND_HOTSPOT",
                "HIGH",
                18,
                "`GameObject.Find*()` called every frame inside Update/FixedUpdate.",
                "Cache references in `Awake()` or assign via `[SerializeField]`.",
            )
        if re.search(r"\bGetComponent(?:InChildren|InParent|s)?\s*<", body):
            add(
                "UPDATE_GETCOMPONENT_HOTSPOT",
                "MEDIUM",
                12,
                "`GetComponent<T>()` called every frame inside Update loop.",
                "Cache the component in `Awake()` / `Start()`.",
            )
        if re.search(r"\.(?:Where|Select|ToList|ToArray|OrderBy)\s*\(", body):
            add(
                "UPDATE_LINQ_GC_ALLOC",
                "HIGH",
                16,
                "LINQ query inside Update loop allocates heap garbage every frame (causes GC spikes).",
                "Replace LINQ in hot loops with `for` loops and pre-allocated lists.",
            )

    # 7. Uncached new WaitForSeconds inside coroutines
    if re.search(r"yield\s+return\s+new\s+WaitForSeconds\s*\(", text):
        add(
            "COROUTINE_NEW_WAITFORSECONDS",
            "MEDIUM",
            10,
            "`yield return new WaitForSeconds(...)` allocates GC memory on each iteration.",
            "Cache `private static readonly WaitForSeconds _wait = new WaitForSeconds(...)`.",
        )

    score = max(0, 100 - min(100, penalty))
    grade = "READY" if score >= 85 else ("WARN" if score >= 55 else "BLOCKED")
    return {
        "file": filename,
        "score": score,
        "grade": grade,
        "finding_count": len(findings),
        "findings": findings,
    }


def scan_unity_yaml(yaml_text: str, filename: str = "Player.prefab") -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []
    count = (yaml_text or "").count("m_Script: {fileID: 0}")
    if count > 0:
        findings.append(
            {
                "file": filename,
                "rule": "MISSING_PREFAB_SCRIPT",
                "severity": "CRITICAL",
                "message": f"Detected {count} missing MonoScript reference(s) (`m_Script: {{fileID: 0}}`).",
                "fix": "Re-assign or remove the broken MonoBehaviour component in Unity Inspector.",
            }
        )
    score = max(0, 100 - count * 30)
    return {"file": filename, "score": score, "finding_count": len(findings), "findings": findings}


def scan_assets_dir(assets_dir: str) -> Dict[str, Any]:
    root = pathlib.Path(assets_dir)
    if not root.exists():
        return {"error": f"Directory not found: {assets_dir}", "score": 0}
    cs_count = 0
    yaml_count = 0
    findings: List[Dict[str, Any]] = []
    for f in root.rglob("*"):
        if not f.is_file():
            continue
        suf = f.suffix.lower()
        rel = f.relative_to(root).as_posix()
        if suf == ".cs":
            cs_count += 1
            findings.extend(scan_csharp_source(f.read_text(encoding="utf-8", errors="ignore"), rel)["findings"])
        elif suf in {".prefab", ".unity"}:
            yaml_count += 1
            findings.extend(scan_unity_yaml(f.read_text(encoding="utf-8", errors="ignore"), rel)["findings"])
    score = max(0, 100 - min(100, len(findings) * 15))
    return {
        "assets_dir": str(root),
        "cs_files": cs_count,
        "yaml_files": yaml_count,
        "score": score,
        "finding_count": len(findings),
        "findings": findings,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python unity_guard.py <cs-file-or-Assets-dir>")
        sys.exit(1)
    p = pathlib.Path(sys.argv[1])
    out = scan_csharp_source(p.read_text(encoding="utf-8", errors="ignore"), p.name) if p.is_file() else scan_assets_dir(str(p))
    print(json.dumps(out, indent=2))

# Live Market Verification Report — Unity ScriptGuard & Build Hygiene (`unity-script-guard`)

- **Verification Date:** 2026-12-08 (Cycle 57 — Autonomous Discovery)
- **Domain:** `unity-asset-store-openupm-tools` (Unity Asset Store Utilities + OpenUPM Package Registry)
- **Primary Live Sources Verified via Built-in Browser:**
  1. `https://assetstore.unity.com/tools/utilities` (4,458 utilities; 70% creator revenue share) — Confirmed strong one-time willingness-to-pay for EditorWindow QA & productivity tools:
     - `Build Report Tool` (**$15.00**, 4.7★, **452 reviews**)
     - `Hierarchy Designer` (**$30.00**, 5.0★, **71 reviews**)
     - `vHierarchy 2` (**$35.00**, 4.9★, **133 reviews**)
     - `Asset Inventory 4` (**$59.00**, 4.8★, **210 reviews**)
     - `Obfuscator Pro v2026` (**$99.99**, 4.8★, **66 reviews**)
     - Low-saturation adjacent niches: `Version-Control` (37 tools), `Generative-Ai` (94 tools), `Ai-Ml-Integration` (127 tools).
  2. `https://openupm.com/` — 4,294 open-source UPM packages with automated Git-tag publishing (zero-cost organic funnel inside Unity Package Manager).
  3. `https://workspace.google.com/marketplace/category/business-tools` — Screened as secondary candidate (15M+ install ceiling, but requires Google OAuth verification review & Cloud project billing setup); Unity UPM + Asset Store chosen for immediate zero-cost shipping.

## Product Strategy
Unity 6 introduced breaking API migrations (`Rigidbody.velocity` -> `linearVelocity`, `FindObjectOfType` -> `FindFirstObjectByType`), and AI-generated C# scripts frequently introduce mobile/VR frame-drop GC allocations inside `Update()`/`FixedUpdate()` plus missing script references in `.prefab`/`.unity` YAML.

**Unity ScriptGuard & Build Hygiene (`com.ontechnologyco.script-guard`)** delivers:
1. **Editor-Only UPM Package (`Editor/UnityScriptGuardWindow.cs` + `.asmdef`):** Zero runtime build bloat; adds `Tools > OnTechnologyCo > ScriptGuard Preflight` with clickable asset ping.
2. **Zero-Dependency CI Scanner CLI (`cli/unity_guard.py`):** 8 deterministic Unity 6 performance, migration, prefab & secret checks runnable without a Unity license.

## Monetization Plan (Zero Upfront Cost)
- **Free MIT Core UPM Package (GitHub + OpenUPM):** Organic funnel via `openupm add com.ontechnologyco.script-guard`.
- **Pro Edition ($19 one-time on Unity Asset Store — 70% share — & authenticated `itch.io` `OnTechnologyCo`):** Auto-refactor scripts for Unity 6 `linearVelocity` / `FindFirstObjectByType`, Build Size & Shader Variant Guard, and CI SARIF export.
- **Cycle 58 Live Shipping Plan:** Publish `OnTechnologyCo/unity-script-guard` (UPM Git-installable + Release `v1.0.0`) + interactive GitHub Pages Unity 6 C# & Prefab Preflight Auditor (`innerHTML` = 0).

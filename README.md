# Unity ScriptGuard & Build Hygiene (`com.ontechnologyco.script-guard`)

**Zero-overhead Unity 6 / 2022.3 LTS EditorWindow UPM Package + Standalone CI Preflight Scanner.**  
Catch `Update()` GC/Find hotspots, Unity 6 deprecated APIs (`Rigidbody.velocity` → `linearVelocity`, `FindObjectOfType` → `FindFirstObjectByType`), uncached `new WaitForSeconds()`, missing `.prefab`/`.unity` MonoScript references, and hardcoded API keys before shipping your build.

- **Live Interactive Unity 6 C# & Prefab Auditor:** https://ontechnologyco.github.io/unity-script-guard/
- **Download Release `v1.0.0`:** https://github.com/OnTechnologyCo/unity-script-guard/releases/latest

## 1-Click Install via Unity Package Manager (UPM)
1. Open Unity → `Window > Package Manager > + > Add package from git URL...`
2. Paste:
   ```
   https://github.com/OnTechnologyCo/unity-script-guard.git
   ```
3. Open `Tools > OnTechnologyCo > ScriptGuard Preflight` and click **Scan Assets/ C# Scripts & Prefabs**.

*(Editor-only `.asmdef` — zero runtime overhead in player builds!)*

## Standalone CI / Local CLI (Zero Dependencies)
```bash
python cli/unity_guard.py path/to/UnityProject/Assets
python -m unittest -v test_unity_guard.py
```

## 8 Deterministic Unity 6 Preflight Rules
1. `HARDCODED_SECRET_CS` — API keys/secrets embedded in client C# scripts.
2. `UNITY6_RIGIDBODY_VELOCITY` — Obsolete `Rigidbody.velocity` (use `.linearVelocity`).
3. `UNITY6_FIND_OBJECT_DEPRECATED` — Obsolete `FindObjectOfType` (use `FindFirstObjectByType`).
4. `UPDATE_FIND_HOTSPOT` — `GameObject.Find*()` called inside `Update()`/`FixedUpdate()`.
5. `UPDATE_GETCOMPONENT_HOTSPOT` — `GetComponent<T>()` called every frame inside `Update()`.
6. `UPDATE_LINQ_GC_ALLOC` — LINQ `.Where()`/`.Select()`/`.ToList()` heap allocations in `Update()`.
7. `COROUTINE_NEW_WAITFORSECONDS` — Uncached `yield return new WaitForSeconds(...)`.
8. `MISSING_PREFAB_SCRIPT` — Broken `m_Script: {fileID: 0}` in `.prefab` / `.unity` YAML.

## License
MIT License — Copyright (c) 2026 OnTechnologyCo.

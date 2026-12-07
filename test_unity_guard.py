import json
import pathlib
import tempfile
import unittest

from cli.unity_guard import scan_assets_dir, scan_csharp_source, scan_unity_yaml


class TestUnityScriptGuard(unittest.TestCase):
    def test_catches_unity6_deprecations_gc_hotspots_and_secrets(self):
        bad_cs = """
using System.Collections;
using System.Linq;
using UnityEngine;

public class BadPlayer : MonoBehaviour {
    private const string API_KEY = "sk-proj-1234567890abcdef1234567890abcdef";
    public Rigidbody rb;

    void Update() {
        var boss = GameObject.Find("Boss");
        var anim = GetComponent<Animator>();
        var list = enemies.Where(e => e.activeSelf).ToList();
        rb.velocity = Vector3.forward * 5f;
        var mgr = FindObjectOfType<GameManager>();
    }

    IEnumerator Blink() {
        while (true) {
            yield return new WaitForSeconds(0.5f);
        }
    }
}
"""
        res = scan_csharp_source(bad_cs, "BadPlayer.cs")
        rules = {f["rule"] for f in res["findings"]}
        self.assertIn("HARDCODED_SECRET_CS", rules)
        self.assertIn("UNITY6_RIGIDBODY_VELOCITY", rules)
        self.assertIn("UNITY6_FIND_OBJECT_DEPRECATED", rules)
        self.assertIn("UPDATE_FIND_HOTSPOT", rules)
        self.assertIn("UPDATE_GETCOMPONENT_HOTSPOT", rules)
        self.assertIn("UPDATE_LINQ_GC_ALLOC", rules)
        self.assertIn("COROUTINE_NEW_WAITFORSECONDS", rules)
        self.assertEqual(res["grade"], "BLOCKED")

    def test_clean_unity6_csharp_scores_100(self):
        clean_cs = """
using UnityEngine;
public class CleanPlayer : MonoBehaviour {
    [SerializeField] private Rigidbody _rb;
    private static readonly WaitForSeconds WaitHalf = new WaitForSeconds(0.5f);
    void FixedUpdate() {
        _rb.linearVelocity = Vector3.forward * 5f;
    }
}
"""
        res = scan_csharp_source(clean_cs, "CleanPlayer.cs")
        self.assertEqual(res["score"], 100)
        self.assertEqual(res["grade"], "READY")

    def test_missing_prefab_script_and_upm_manifest(self):
        prefab = "MonoBehaviour:\n  m_Script: {fileID: 0}\n"
        res = scan_unity_yaml(prefab, "Broken.prefab")
        self.assertEqual(res["findings"][0]["rule"], "MISSING_PREFAB_SCRIPT")

        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "Broken.prefab").write_text(prefab, encoding="utf-8")
            dir_res = scan_assets_dir(tmp)
            self.assertEqual(dir_res["yaml_files"], 1)
            self.assertEqual(dir_res["finding_count"], 1)

        pkg = json.loads((pathlib.Path(__file__).parent / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["name"], "com.ontechnologyco.script-guard")


if __name__ == "__main__":
    unittest.main()

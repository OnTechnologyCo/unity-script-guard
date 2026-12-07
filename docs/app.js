// DOM-safe client-side Unity 6 C# & Prefab Preflight Auditor

const SAMPLES = {
  cs_risky: `using System.Collections;
using System.Linq;
using UnityEngine;

public class BadPlayer : MonoBehaviour {
    private const string API_KEY = "sk-proj-1234567890abcdef1234567890abcdef";
    public Rigidbody rb;

    void Update() {
        var boss = GameObject.Find("Boss");
        var anim = GetComponent<Animator>();
        var active = enemies.Where(e => e.activeSelf).ToList();
        rb.velocity = Vector3.forward * 5f;
        var mgr = FindObjectOfType<GameManager>();
    }

    IEnumerator Blink() {
        yield return new WaitForSeconds(0.5f);
    }
}`,
  cs_clean: `using UnityEngine;

public class CleanPlayer : MonoBehaviour {
    [SerializeField] private Rigidbody _rb;
    private static readonly WaitForSeconds WaitHalf = new WaitForSeconds(0.5f);

    void FixedUpdate() {
        _rb.linearVelocity = Vector3.forward * 5f;
    }
}`,
  prefab_risky: `%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_Script: {fileID: 0}
  m_Name: BrokenComponent`,
  prefab_clean: `%YAML 1.1
--- !u!114 &11400000
MonoBehaviour:
  m_Script: {fileID: 11500000, guid: 9a8b7c6d5e4f3a2b1c0d, type: 3}`
};

let currentTab = 'cs';
const codeInput = document.getElementById('codeInput');
const inputLabel = document.getElementById('inputLabel');
const scoreBanner = document.getElementById('scoreBanner');
const findingsList = document.getElementById('findingsList');
const rawOutput = document.getElementById('rawOutput');

function scanCs(text) {
  const findings = [];
  let penalty = 0;
  const add = (rule, severity, weight, msg, fix) => {
    penalty += weight;
    findings.push({ rule, severity, msg, fix });
  };

  if (/\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16})\b/.test(text)) {
    add('HARDCODED_SECRET_CS', 'CRITICAL', 30, 'Hardcoded API key exposed in client C# script.', 'Move secrets to backend proxy.');
  }
  if (/\b(?:rb|rigidbody|body|_rb)\w*\.velocity\b/i.test(text)) {
    add('UNITY6_RIGIDBODY_VELOCITY', 'HIGH', 15, 'Rigidbody.velocity is deprecated in Unity 6.', 'Use .linearVelocity.');
  }
  if (/\bFindObjects?OfType\b/.test(text)) {
    add('UNITY6_FIND_OBJECT_DEPRECATED', 'HIGH', 15, 'FindObjectOfType is obsolete in Unity 6.', 'Use FindFirstObjectByType<T>().');
  }

  for (const m of text.matchAll(/void\s+(?:Fixed|Late)?Update\s*\([^)]*\)\s*\{([\s\S]{0,1500}?)\}/gm)) {
    const body = m[1];
    if (/\b(?:GameObject\.Find|FindWithTag|FindGameObjects?WithTag)\s*\(/.test(body)) {
      add('UPDATE_FIND_HOTSPOT', 'HIGH', 18, 'GameObject.Find*() called every frame in Update().', 'Cache reference in Awake().');
    }
    if (/\bGetComponent(?:InChildren|InParent|s)?\s*</.test(body)) {
      add('UPDATE_GETCOMPONENT_HOTSPOT', 'MEDIUM', 12, 'GetComponent<T>() called every frame in Update().', 'Cache component in Awake().');
    }
    if (/\.(?:Where|Select|ToList|ToArray|OrderBy)\s*\(/.test(body)) {
      add('UPDATE_LINQ_GC_ALLOC', 'HIGH', 16, 'LINQ query in Update() allocates heap garbage every frame.', 'Use for loops and pre-allocated lists.');
    }
  }

  if (/yield\s+return\s+new\s+WaitForSeconds\s*\(/.test(text)) {
    add('COROUTINE_NEW_WAITFORSECONDS', 'MEDIUM', 10, 'Uncached new WaitForSeconds() allocates GC memory.', 'Cache static readonly WaitForSeconds.');
  }

  const score = Math.max(0, 100 - Math.min(100, penalty));
  const grade = score >= 85 ? 'READY' : score >= 55 ? 'WARN' : 'BLOCKED';
  return { score, grade, findingCount: findings.length, findings };
}

function scanPrefab(text) {
  const matches = text.match(/m_Script:\s*\{fileID:\s*0\}/g) || [];
  const findings = matches.length
    ? [{ rule: 'MISSING_PREFAB_SCRIPT', severity: 'CRITICAL', msg: `Detected ${matches.length} missing MonoScript reference(s).`, fix: 'Re-assign or remove broken component in Inspector.' }]
    : [];
  const score = Math.max(0, 100 - matches.length * 30);
  const grade = score >= 85 ? 'READY' : score >= 55 ? 'WARN' : 'BLOCKED';
  return { score, grade, findingCount: findings.length, findings };
}

function run() {
  const res = currentTab === 'cs' ? scanCs(codeInput.value || '') : scanPrefab(codeInput.value || '');
  scoreBanner.textContent = `Unity 6 Readiness: ${res.score}/100 (${res.grade}) · ${res.findingCount} finding(s)`;
  scoreBanner.className = 'score-banner ' + (res.grade === 'READY' ? 'score-ready' : res.grade === 'WARN' ? 'score-warn' : 'score-block');

  const rows = (res.findings.length ? res.findings : [{ severity: 'LOW', rule: 'CLEAN', msg: 'All Unity 6 preflight checks passed!', fix: 'Ready to build.' }]).map((f) => {
    const li = document.createElement('li');
    li.className = 'sev-' + f.severity;
    li.textContent = `[${f.severity}] ${f.rule}: ${f.msg} Fix: ${f.fix}`;
    return li;
  });
  findingsList.replaceChildren(...rows);
  rawOutput.textContent = JSON.stringify(res, null, 2);
}

document.querySelectorAll('.tab').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    currentTab = btn.dataset.tab;
    inputLabel.textContent = currentTab === 'cs' ? 'Paste Unity C# MonoBehaviour (.cs)' : 'Paste Unity .prefab or .unity YAML';
    codeInput.value = currentTab === 'cs' ? SAMPLES.cs_risky : SAMPLES.prefab_risky;
    run();
  });
});

document.getElementById('scanBtn').addEventListener('click', run);
document.getElementById('riskyBtn').addEventListener('click', () => { codeInput.value = currentTab === 'cs' ? SAMPLES.cs_risky : SAMPLES.prefab_risky; run(); });
document.getElementById('cleanBtn').addEventListener('click', () => { codeInput.value = currentTab === 'cs' ? SAMPLES.cs_clean : SAMPLES.prefab_clean; run(); });

codeInput.value = SAMPLES.cs_risky;
run();

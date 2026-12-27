#!/usr/bin/env python3
"""Offline self-test for SourceGround. No network, no hidden-case data.

Runs prepare_pack -> finalize on the SYNTHETIC interface demo, checks that a
fabricated quote is rejected, and audits the skill's own file-count/size rules.
All temporary work is outside the skill directory.
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run(cmd: list[str], env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, env=env, text=True, encoding="utf-8", errors="replace", capture_output=True)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    scripts = root / "scripts"
    demo_in = root / "examples" / "demo_input"
    draft_path = root / "examples" / "demo_draft.json"
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    checks: list[dict[str, object]] = []

    def record(name: str, ok: bool, detail: object = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    with tempfile.TemporaryDirectory(prefix="sourceground-selftest-") as td:
        tmp = Path(td)
        pack = tmp / "pack"
        out = tmp / "out"
        prep = run([sys.executable, str(scripts / "prepare_pack.py"), "--input", str(demo_in),
                    "--work", str(pack)], env)
        record("prepare_pack exit 0", prep.returncode == 0, prep.stderr[-500:])
        manifest = json.loads((pack / "manifest.json").read_text(encoding="utf-8")) if prep.returncode == 0 else {}
        record("demo extraction ok", manifest.get("extraction_status") == "ok", manifest.get("extraction_status"))
        record("demo blocks >= 20", int(manifest.get("block_count", 0)) >= 20, manifest.get("block_count"))
        cand = json.loads((pack / "outline_candidates.json").read_text(encoding="utf-8")) if prep.returncode == 0 else []
        labels = [c.get("label") for c in cand if isinstance(c, dict)]
        record("headings hinted", all(x in labels for x in ("Abstract", "1 Introduction", "5 Limitations")), labels)

        fin = run([sys.executable, str(scripts / "finalize.py"), "--draft", str(draft_path),
                   "--pack", str(pack), "--out", str(out), "--case", str(demo_in / "case.json")], env)
        record("finalize valid draft exit 0", fin.returncode == 0, fin.stderr[-500:])
        if fin.returncode == 0:
            result = json.loads((out / "result.json").read_text(encoding="utf-8"))
            report = json.loads((out / "validation_report.json").read_text(encoding="utf-8"))
            notes = (out / "notes.md").read_text(encoding="utf-8")
            record("result success", result.get("status") == "success", result.get("status"))
            record("25/25 quotes matched", report.get("checks", {}).get("quote_matched") == 25,
                   report.get("checks"))
            record("no validation errors", report.get("errors") == [], report.get("errors"))
            record("10 section notes", report.get("stats", {}).get("section_count") == 10,
                   report.get("stats", {}).get("section_count"))
            record("rendered notes", "证据账本" in notes and "S01-SUM01" in notes, len(notes))
        else:
            record("result artifacts exist", False, "finalize positive run failed")

        # Negative test: a fluent but fabricated quotation must fail.
        tampered = copy.deepcopy(json.loads(draft_path.read_text(encoding="utf-8")))
        tampered["evidence"][0]["quote"] = "This fabricated sentence is absent from every source block."
        bad_draft = tmp / "tampered.json"
        bad_draft.write_text(json.dumps(tampered, ensure_ascii=False), encoding="utf-8")
        bad_out = tmp / "bad_out"
        bad = run([sys.executable, str(scripts / "finalize.py"), "--draft", str(bad_draft),
                   "--pack", str(pack), "--out", str(bad_out), "--case", str(demo_in / "case.json")], env)
        record("fabricated quote rejected", bad.returncode == 1, bad.returncode)
        bad_report = {}
        if (bad_out / "validation_report.json").is_file():
            bad_report = json.loads((bad_out / "validation_report.json").read_text(encoding="utf-8"))
        error_blob = "\n".join(str(x) for x in bad_report.get("errors", []))
        record("mismatch explains anchor", "quote does not occur in block" in error_blob, bad_report.get("errors"))
        record("invalid run did not publish result", not (bad_out / "result.json").exists(), None)

    # Resource contract from the challenge: <=50 UTF-8 text files, <=500KB each, <=2MB total, no symlinks.
    files = sorted(p for p in root.rglob("*") if p.is_file())
    bad_utf8: list[str] = []
    oversized: list[str] = []
    symlinks: list[str] = []
    total = 0
    for p in files:
        if p.is_symlink():
            symlinks.append(str(p.relative_to(root)))
        b = p.read_bytes()
        total += len(b)
        if len(b) > 500 * 1024:
            oversized.append(str(p.relative_to(root)))
        try:
            b.decode("utf-8")
        except UnicodeDecodeError:
            bad_utf8.append(str(p.relative_to(root)))
    record("file count <= 50", len(files) <= 50, len(files))
    record("each file <= 500KB", not oversized, oversized)
    record("total <= 2MB", total <= 2 * 1024 * 1024, total)
    record("all files UTF-8 text", not bad_utf8, bad_utf8)
    record("no symlinks", not symlinks, symlinks)

    ok = all(bool(c["ok"]) for c in checks)
    print(json.dumps({"selftest_passed": ok, "skill_root": str(root), "file_count": len(files),
                      "total_bytes": total, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    raise SystemExit(main())

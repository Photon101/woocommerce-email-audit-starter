from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_cli_writes_markdown_and_json(tmp_path: Path) -> None:
    markdown = tmp_path / "report.md"
    json_path = tmp_path / "report.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "woocommerce_email_audit",
            str(ROOT / "examples" / "sample-wp-content"),
            "--logs",
            str(ROOT / "examples" / "sample-logs"),
            "--markdown",
            str(markdown),
            "--json",
            str(json_path),
        ],
        cwd=ROOT,
        env={"PYTHONPATH": str(ROOT / "src")},
        text=True,
        capture_output=True,
        check=True,
    )
    assert result.returncode == 0
    report = markdown.read_text(encoding="utf-8")
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert "WooCommerce Email Audit Report" in report
    assert data["finding_count"] >= 5
    assert any(f["rule"] == "email-class-filter" for f in data["findings"])
    assert any(f["rule"] == "smtp-auth-failure" for f in data["findings"])


def test_no_findings_still_has_live_test_checklist(tmp_path: Path) -> None:
    target = tmp_path / "wp-content"
    target.mkdir()
    (target / "index.php").write_text("<?php // Silence is golden.\n", encoding="utf-8")
    output = subprocess.check_output(
        [sys.executable, "-m", "woocommerce_email_audit", str(target)],
        cwd=ROOT,
        env={"PYTHONPATH": str(ROOT / "src")},
        text=True,
    )
    assert "No obvious code/log causes found" in output
    assert "Live Test Checklist" in output

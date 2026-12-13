import os

import health_check
import report

RESULTS = [
    {"check": "disk", "target": "/", "status": "OK", "message": "40% used"},
    {"check": "memory", "target": "RAM", "status": "WARNING", "message": "85% used"},
]


def test_overall_status():
    assert report.overall_status([{"status": "OK"}, {"status": "OK"}]) == "OK"
    assert report.overall_status([{"status": "OK"}, {"status": "WARNING"}]) == "WARNING"
    assert report.overall_status([{"status": "WARNING"}, {"status": "CRITICAL"}]) == "CRITICAL"


def test_build_report():
    text = report.build_report("test-server", RESULTS, "2026-12-13 10:00:00")
    assert "test-server" in text
    assert "Overall status: WARNING" in text
    assert "OK: 1   WARNING: 1   CRITICAL: 0" in text


def test_save_report(tmp_path):
    path = report.save_report("hello", str(tmp_path), "20261213_100000")
    assert os.path.basename(path) == "health_report_20261213_100000.txt"
    with open(path) as f:
        assert f.read() == "hello\n"


def test_email_skipped_without_credentials(monkeypatch):
    monkeypatch.delenv("SMTP_USER", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    assert report.send_email({"to": ["a@b.com"]}, "subject", "body") is False


def test_run_all_checks_uses_config(monkeypatch):
    # replace the real checks with fake ones so this test is fast and predictable
    monkeypatch.setattr(health_check.checks, "check_disk",
                        lambda path, w, c: {"check": "disk", "target": path, "status": "OK", "message": ""})
    monkeypatch.setattr(health_check.checks, "check_process",
                        lambda name: {"check": "process", "target": name, "status": "CRITICAL", "message": ""})

    config = {"disk": {"paths": ["/", "/data"], "warning_percent": 80, "critical_percent": 90},
              "processes": ["nginx"]}
    results = health_check.run_all_checks(config)

    assert [r["target"] for r in results] == ["/", "/data", "nginx"]
    assert report.overall_status(results) == "CRITICAL"

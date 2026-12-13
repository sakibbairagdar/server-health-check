# health_check.py
# Main script. Reads config.json, runs all checks, prints a report,
# saves it to the reports/ folder and (optionally) emails it.
#
# Usage:
#   python health_check.py
#   python health_check.py --config my_config.json --email
#
# Exit codes (so a scheduler / CI job can react to it):
#   0 = everything OK, 1 = at least one WARNING, 2 = at least one CRITICAL

import argparse
import json
import sys
from datetime import datetime

import checks
import report

EXIT_CODES = {"OK": 0, "WARNING": 1, "CRITICAL": 2}


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run_all_checks(config):
    results = []

    disk = config.get("disk", {})
    for path in disk.get("paths", []):
        results.append(checks.check_disk(path, disk["warning_percent"], disk["critical_percent"]))

    if "memory" in config:
        mem = config["memory"]
        results.append(checks.check_memory(mem["warning_percent"], mem["critical_percent"]))

    if "cpu" in config:
        cpu = config["cpu"]
        results.append(checks.check_cpu(cpu["warning_percent"], cpu["critical_percent"]))

    for name in config.get("processes", []):
        results.append(checks.check_process(name))

    for p in config.get("ports", []):
        results.append(checks.check_port(p["name"], p["host"], p["port"]))

    for u in config.get("urls", []):
        results.append(checks.check_url(u["name"], u["url"]))

    return results


def main():
    parser = argparse.ArgumentParser(description="Simple server health check")
    parser.add_argument("--config", default="config.json", help="path to the config file")
    parser.add_argument("--email", action="store_true", help="send the report by email")
    parser.add_argument("--output-dir", default="reports", help="folder to save reports in")
    args = parser.parse_args()

    try:
        config = load_config(args.config)
    except FileNotFoundError:
        print(f"Config file not found: {args.config}")
        print("Tip: copy config.example.json to config.json and edit it")
        sys.exit(2)

    now = datetime.now()
    server_name = config.get("server_name", "server")

    results = run_all_checks(config)
    status = report.overall_status(results)
    text = report.build_report(server_name, results, now.strftime("%Y-%m-%d %H:%M:%S"))

    print(text)
    saved_to = report.save_report(text, args.output_dir, now.strftime("%Y%m%d_%H%M%S"))
    print(f"\nReport saved to {saved_to}")

    email_config = config.get("email", {})
    if args.email or email_config.get("enabled"):
        subject = f"[{status}] Health check - {server_name} - {now.strftime('%d %b %Y %H:%M')}"
        report.send_email(email_config, subject, text)

    sys.exit(EXIT_CODES[status])


if __name__ == "__main__":
    main()

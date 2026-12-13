# report.py
# Builds the text report and sends it by email.

import os
import smtplib
from email.message import EmailMessage


def overall_status(results):
    """Worst status wins: any CRITICAL -> CRITICAL, else any WARNING -> WARNING, else OK."""
    statuses = [r["status"] for r in results]
    if "CRITICAL" in statuses:
        return "CRITICAL"
    if "WARNING" in statuses:
        return "WARNING"
    return "OK"


def build_report(server_name, results, timestamp):
    lines = []
    lines.append("=" * 70)
    lines.append(f"Health check report - {server_name}")
    lines.append(f"Time: {timestamp}")
    lines.append(f"Overall status: {overall_status(results)}")
    lines.append("=" * 70)
    lines.append(f"{'STATUS':<10} {'CHECK':<8} {'TARGET':<25} DETAILS")
    lines.append("-" * 70)

    for r in results:
        lines.append(f"{r['status']:<10} {r['check']:<8} {r['target']:<25} {r['message']}")

    # count how many of each status
    counts = {"OK": 0, "WARNING": 0, "CRITICAL": 0}
    for r in results:
        counts[r["status"]] += 1

    lines.append("-" * 70)
    lines.append(f"OK: {counts['OK']}   WARNING: {counts['WARNING']}   CRITICAL: {counts['CRITICAL']}")
    return "\n".join(lines)


def save_report(report_text, output_dir, file_timestamp):
    os.makedirs(output_dir, exist_ok=True)
    file_path = os.path.join(output_dir, f"health_report_{file_timestamp}.txt")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(report_text + "\n")
    return file_path


def send_email(email_config, subject, body):
    """
    Send the report by email.
    Username and password come from environment variables (SMTP_USER / SMTP_PASSWORD),
    never from the config file, so they don't end up in git.
    """
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    if not user or not password:
        print("Email skipped: set SMTP_USER and SMTP_PASSWORD environment variables")
        return False
    if not email_config.get("to"):
        print("Email skipped: no 'to' addresses in the config")
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = email_config.get("from") or user
    msg["To"] = ", ".join(email_config["to"])
    msg.set_content(body)

    with smtplib.SMTP(email_config["smtp_server"], email_config["smtp_port"], timeout=20) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)

    print(f"Email sent to {msg['To']}")
    return True

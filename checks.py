# checks.py
# Each function checks one thing and returns a dict like:
#   {"check": "disk", "target": "/", "status": "OK", "message": "45% used (120 GB free)"}
#
# status is one of: OK, WARNING, CRITICAL

import shutil
import socket
import urllib.error
import urllib.request

import psutil


def get_status(value, warning, critical):
    """Compare a percentage against the warning/critical limits."""
    if value >= critical:
        return "CRITICAL"
    if value >= warning:
        return "WARNING"
    return "OK"


def check_disk(path, warning, critical):
    try:
        usage = shutil.disk_usage(path)
    except OSError as e:
        return {"check": "disk", "target": path, "status": "CRITICAL", "message": f"cannot read disk: {e}"}

    used_percent = round(usage.used / usage.total * 100, 1)
    free_gb = round(usage.free / (1024 ** 3), 1)
    return {
        "check": "disk",
        "target": path,
        "status": get_status(used_percent, warning, critical),
        "message": f"{used_percent}% used ({free_gb} GB free)",
    }


def check_memory(warning, critical):
    mem = psutil.virtual_memory()
    available_gb = round(mem.available / (1024 ** 3), 1)
    return {
        "check": "memory",
        "target": "RAM",
        "status": get_status(mem.percent, warning, critical),
        "message": f"{mem.percent}% used ({available_gb} GB available)",
    }


def check_cpu(warning, critical):
    # measure for 1 second, otherwise the first reading is always 0
    cpu = psutil.cpu_percent(interval=1)
    return {
        "check": "cpu",
        "target": "CPU",
        "status": get_status(cpu, warning, critical),
        "message": f"{cpu}% used",
    }


def check_process(name):
    """
    Check if a process is running (like `ps -ef | grep name`).
    Looks at the process name and the full command line, so "myapp.jar"
    is found even though the process name is just "java".
    """
    for proc in psutil.process_iter(["name", "cmdline"]):
        proc_name = proc.info["name"] or ""
        # cmdline can be None if we don't have permission to read it
        command_line = " ".join(proc.info["cmdline"] or [])
        if name.lower() in proc_name.lower() or name.lower() in command_line.lower():
            return {"check": "process", "target": name, "status": "OK", "message": "running"}

    return {"check": "process", "target": name, "status": "CRITICAL", "message": "not running"}


def check_port(name, host, port, timeout=3):
    """Try to open a TCP connection, same idea as `telnet host port`."""
    target = f"{name} ({host}:{port})"
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {"check": "port", "target": target, "status": "OK", "message": "port is open"}
    except OSError as e:
        return {"check": "port", "target": target, "status": "CRITICAL", "message": f"cannot connect: {e}"}


def check_url(name, url, timeout=10):
    """Call a URL and check it returns HTTP 200, like `curl -I url`."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "server-health-check"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            code = response.status
    except urllib.error.HTTPError as e:
        # server answered, but with an error code like 404 or 503
        return {"check": "url", "target": name, "status": "CRITICAL", "message": f"HTTP {e.code}"}
    except Exception as e:
        return {"check": "url", "target": name, "status": "CRITICAL", "message": f"request failed: {e}"}

    if code == 200:
        return {"check": "url", "target": name, "status": "OK", "message": f"HTTP {code}"}
    return {"check": "url", "target": name, "status": "WARNING", "message": f"HTTP {code}"}

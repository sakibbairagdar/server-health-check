import socket
from collections import namedtuple

import checks


def test_get_status():
    assert checks.get_status(50, 80, 90) == "OK"
    assert checks.get_status(80, 80, 90) == "WARNING"
    assert checks.get_status(85, 80, 90) == "WARNING"
    assert checks.get_status(95, 80, 90) == "CRITICAL"


def test_check_disk_real_path():
    result = checks.check_disk("/", 101, 102)  # limits above 100 so it is always OK
    assert result["status"] == "OK"
    assert "% used" in result["message"]


def test_check_disk_full(monkeypatch):
    # pretend the disk is 95% full
    Usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(checks.shutil, "disk_usage", lambda path: Usage(100, 95, 5))
    result = checks.check_disk("/", 80, 90)
    assert result["status"] == "CRITICAL"
    assert result["message"].startswith("95.0% used")


def test_check_disk_bad_path():
    result = checks.check_disk("/this/path/does/not/exist", 80, 90)
    assert result["status"] == "CRITICAL"


def test_check_memory(monkeypatch):
    Mem = namedtuple("Mem", "percent available")
    monkeypatch.setattr(checks.psutil, "virtual_memory", lambda: Mem(85.0, 2 * 1024 ** 3))
    result = checks.check_memory(80, 90)
    assert result["status"] == "WARNING"
    assert "2.0 GB available" in result["message"]


def test_check_process_running():
    # the process running this test always exists, so look for its own name
    my_name = checks.psutil.Process().name()
    assert checks.check_process(my_name)["status"] == "OK"


def test_check_process_by_command_line(monkeypatch):
    # like a java app: process name is "java" but the command line has the jar name
    class FakeProcess:
        info = {"name": "java", "cmdline": ["java", "-jar", "/opt/app/myapp.jar"]}

    monkeypatch.setattr(checks.psutil, "process_iter", lambda attrs: [FakeProcess()])
    assert checks.check_process("myapp.jar")["status"] == "OK"
    assert checks.check_process("otherapp")["status"] == "CRITICAL"


def test_check_process_missing():
    assert checks.check_process("process_that_does_not_exist_123")["status"] == "CRITICAL"


def test_check_port_open_and_closed():
    # open a port on this machine, check it, then close it and check again
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen()
    port = server.getsockname()[1]

    assert checks.check_port("test", "127.0.0.1", port)["status"] == "OK"
    server.close()
    assert checks.check_port("test", "127.0.0.1", port, timeout=1)["status"] == "CRITICAL"


def test_check_url_failure():
    result = checks.check_url("bad", "http://127.0.0.1:1", timeout=2)
    assert result["status"] == "CRITICAL"


def start_local_web_server(status_code):
    """Start a tiny web server on a free port that always answers with status_code."""
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(status_code)
            self.end_headers()

        def log_message(self, *args):
            pass  # keep test output quiet

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def test_check_url_ok():
    server = start_local_web_server(200)
    url = f"http://127.0.0.1:{server.server_port}/"
    assert checks.check_url("local", url)["status"] == "OK"
    server.shutdown()


def test_check_url_server_error():
    server = start_local_web_server(503)
    url = f"http://127.0.0.1:{server.server_port}/"
    result = checks.check_url("local", url)
    assert result["status"] == "CRITICAL"
    assert result["message"] == "HTTP 503"
    server.shutdown()

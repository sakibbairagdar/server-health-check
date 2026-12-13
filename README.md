# Server Health Check 🩺

![CI](https://github.com/sakibbairagdar/server-health-check/actions/workflows/ci.yml/badge.svg)

A Python script that checks if a server is healthy and gives you a simple report:

- 💾 **Disk** usage for one or more drives/mount points
- 🧠 **Memory** (RAM) usage
- ⚙️ **CPU** usage
- 🔁 Whether important **processes** are running
- 🔌 Whether **ports** are open (like `telnet host port`)
- 🌐 Whether **websites / URLs** return HTTP 200 (like `curl -I`)

Every check gets a status of **OK**, **WARNING** or **CRITICAL** based on limits you set in a JSON config file. The report is printed, saved to a file and can be **emailed**. The script's **exit code** tells a scheduler or CI job if something is wrong.

It runs on **Windows and Linux**.

---

## Why I made this

At work I maintain Perl and Shell scripts that run scheduled health checks on our servers and email a status report every day. I'm learning Python, so I rewrote the same idea in Python as practice. I wanted to see how things I normally do in Perl (hashes, regex, system commands, sending mail) look in Python.

I also wanted to set up GitHub Actions for my own project:
- **CI** runs lint + tests on every push and pull request, on both Ubuntu and Windows
- a **daily scheduled job** uses the same script as a small website uptime monitor

---

## Example output

```
======================================================================
Health check report - my-server
Time: 2026-12-13 15:30:12
Overall status: WARNING
======================================================================
STATUS     CHECK    TARGET                    DETAILS
----------------------------------------------------------------------
OK         disk     /                         62.4% used (88.1 GB free)
WARNING    memory   RAM                       83.5% used (2.6 GB available)
OK         cpu      CPU                       12.0% used
OK         process  python                    running
OK         port     Google DNS (8.8.8.8:53)   port is open
OK         url      GitHub                    HTTP 200
OK         url      Google                    HTTP 200
----------------------------------------------------------------------
OK: 6   WARNING: 1   CRITICAL: 0

Report saved to reports\health_report_20261213_153012.txt
```

---

## Project files

```
server-health-check/
├── health_check.py        # main script: reads config, runs checks, prints/saves/emails report
├── checks.py              # one function per check (disk, memory, cpu, process, port, url)
├── report.py              # builds the report text, saves it, sends the email
├── config.example.json    # example config, copy it to config.json
├── websites.json          # config used by the daily website check workflow
├── requirements.txt       # only one library needed: psutil
├── tests/
│   ├── test_checks.py
│   ├── test_report.py
│   └── ci_config.json     # config used in CI
└── .github/workflows/
    ├── ci.yml             # lint + tests on every push / PR (Ubuntu + Windows)
    └── website-check.yml  # daily website check (scheduled)
```

---

## How to run it

### 1. Get the code

```bash
git clone https://github.com/sakibbairagdar/server-health-check.git
cd server-health-check
```

### 2. Create a virtual environment and install

**Windows (cmd):**
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**Linux / Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Create your config

Copy `config.example.json` to `config.json` and change it for your server:

```json
{
  "server_name": "my-server",
  "disk": { "paths": ["/"], "warning_percent": 80, "critical_percent": 90 },
  "memory": { "warning_percent": 80, "critical_percent": 90 },
  "cpu": { "warning_percent": 80, "critical_percent": 95 },
  "processes": ["python"],
  "ports": [ {"name": "Google DNS", "host": "8.8.8.8", "port": 53} ],
  "urls": [ {"name": "GitHub", "url": "https://github.com"} ]
}
```

- On Windows, `"/"` means the drive you run the script from. You can also write `"C:\\"` or `"D:\\"`.
- Remove any section you don't need. For example, without `"ports"` no port check runs.
- `config.json` is in `.gitignore`, so your real server names and emails don't get pushed.

### 4. Run it

```bash
python health_check.py
python health_check.py --config other_server.json
python health_check.py --email
```

Reports are saved in the `reports/` folder with the date and time in the file name.

---

## Exit codes

| Code | Meaning |
|---|---|
| `0` | everything OK |
| `1` | at least one WARNING |
| `2` | at least one CRITICAL |

This is the same idea as Nagios-style checks. A scheduler (Task Scheduler, cron, UAC, Jenkins, GitHub Actions) can look at the exit code and mark the job as failed or send an alert.

---

## Sending the report by email

1. In `config.json` set the `email` section (`smtp_server`, `smtp_port`, `to`) and `"enabled": true`, or pass `--email` when running.
2. Set the login details as **environment variables** (not in the config file, so they never get committed):

**Windows (cmd):**
```
set SMTP_USER=you@gmail.com
set SMTP_PASSWORD=your_app_password
```

**Linux:**
```bash
export SMTP_USER=you@gmail.com
export SMTP_PASSWORD=your_app_password
```

For Gmail you need an **App Password** (Google Account → Security → 2-Step Verification → App passwords), not your normal password.

The subject line has the status in it, e.g. `[WARNING] Health check - my-server - 13 Dec 2026 15:30`, so you can make mail filters for CRITICAL.

---

## Running it on a schedule

**Linux (cron)**: every day at 9 AM:
```
0 9 * * * cd /home/user/server-health-check && venv/bin/python health_check.py --email
```

**Windows (Task Scheduler)**: create a basic task, choose a daily trigger, and set:
- Program: `D:\path\to\server-health-check\venv\Scripts\python.exe`
- Arguments: `health_check.py --email`
- Start in: `D:\path\to\server-health-check`

---

## GitHub Actions

### `ci.yml`: every push and pull request

Runs on a **matrix of Ubuntu and Windows**:
1. install Python 3.12 and the requirements
2. **flake8** for code style
3. **pytest** (16 tests)
4. runs `health_check.py` on the GitHub runner itself with `tests/ci_config.json`. If the script crashes or finds a problem, the job fails.

### `website-check.yml`: daily at 8:30 AM IST

- Uses the same script with `websites.json` (only URL checks) as a simple **uptime monitor**
- If a website is down the script exits with `2`, the job fails, and **GitHub emails me** about the failed run
- The report is uploaded as an **artifact** you can download from the run page
- Can also be started manually from **Actions → Daily website check → Run workflow**

---

## Tests

```bash
pip install pytest flake8
pytest -v
flake8 .
```

The tests don't depend on the real machine being healthy. For example, the disk and memory tests use `monkeypatch` to pretend the disk is 95% full. The port and URL tests start a small server on `localhost` and check against it.

---

## Perl / Shell → Python (notes for myself)

I come from Perl and Shell, so these are the things I had to look up while writing this:

| What I wanted | Perl / Shell | Python |
|---|---|---|
| hash | `my %h = (a => 1);` | `h = {"a": 1}` |
| array | `my @list = (1, 2);` | `items = [1, 2]` |
| loop over a list | `foreach my $x (@list) { }` | `for x in items:` |
| read a JSON config | `JSON::decode_json` | `json.load(f)` |
| regex match | `if ($s =~ /error/i)` | `if re.search("error", s, re.I):` |
| disk usage | `df -h` | `shutil.disk_usage(path)` |
| is a process running | `ps -ef \| grep name` | `psutil.process_iter()` |
| is a port open | `telnet host port` / `nc -z` | `socket.create_connection((host, port))` |
| check a URL | `curl -s -o /dev/null -w "%{http_code}"` | `urllib.request.urlopen(url)` |
| send mail | `Net::SMTP` / `mailx` | `smtplib` + `EmailMessage` |
| command line options | `Getopt::Long` | `argparse` |
| exit with a code | `exit 2;` | `sys.exit(2)` |
| string formatting | `sprintf("%-10s", $s)` | `f"{s:<10}"` |

---

## What I want to add next

- [ ] Check SSL certificate expiry for the URLs
- [ ] Keep a history of results (CSV or SQLite) to see trends
- [ ] Send alerts to Microsoft Teams / Slack instead of only email
- [ ] Run checks on remote servers over SSH
- [ ] Package it as a Docker image

---

## Contact

**Sakib Bairagdar**: [LinkedIn](https://linkedin.com/in/sakib-bairagdar) · sakib.bairagdar@gmail.com

"""查询当前 Codex 和 Antigravity Gemini 额度，不发起模型任务。"""
from datetime import datetime
import json
from pathlib import Path
import shutil
import signal
import subprocess


def local_time(timestamp):
    return datetime.fromtimestamp(timestamp).astimezone().strftime("%m-%d %H:%M %Z")


def codex_usage():
    binary = shutil.which("codex") or "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
    if not Path(binary).is_file():
        raise FileNotFoundError
    # Keep stdin open until the app server has returned the rate limits.
    with subprocess.Popen([binary, "app-server"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) as proc:
        def request(message):
            print(json.dumps(message), file=proc.stdin, flush=True)
            if "id" in message:
                for line in proc.stdout:
                    reply = json.loads(line)
                    if reply.get("id") == message["id"]:
                        return reply["result"]
                raise EOFError

        try:
            signal.alarm(20)
            request({"id": 1, "method": "initialize",
                     "params": {"clientInfo": {"name": "usage_check", "version": "1.0"}}})
            request({"method": "initialized"})
            result = request({"id": 2, "method": "account/rateLimits/read", "params": {}})
        finally:
            signal.alarm(0)
            if proc.poll() is None:
                proc.kill()
    limits = result["rateLimits"]
    if result.get("ordinaryUsageAllowed") is False or limits.get("spendControlReached"):
        raise PermissionError
    return {w["windowDurationMins"]: (100 - w["usedPercent"], w["resetsAt"])
            for w in (limits["primary"], limits["secondary"]) if w}


def gemini_usage():
    text = subprocess.check_output(["agy", "usage"], text=True, timeout=30,
                                   stderr=subprocess.DEVNULL)
    windows = {"Five Hour Limit Remaining": 300, "Weekly Limit Remaining": 10080}
    data = {}
    for row in text.splitlines():
        fields = row.split("\t")
        if len(fields) == 4 and fields[0] == "Gemini Models" and fields[1] in windows:
            reset = datetime.fromisoformat(fields[3].replace("Z", "+00:00"))
            data[windows[fields[1]]] = (float(fields[2].rstrip("%")), reset.timestamp())
    return data


def timeout_handler(*_):
    raise TimeoutError


if __name__ == "__main__":
    signal.signal(signal.SIGALRM, timeout_handler)
    failed = False
    for name, read in [("Codex", codex_usage), ("Gemini", gemini_usage)]:
        try:
            data = read()
            now = datetime.now().timestamp()
            print(name, "查询时间", local_time(now))
            for minutes, label in [(300, "5 小时"), (10080, "每周")]:
                remaining, reset = data[minutes]
                if not 0 <= remaining <= 100 or reset <= now:
                    raise ValueError
                print(f"  {label}剩余 {remaining:g}%  重置 {local_time(reset)}")
                failed |= remaining == 0
        except (OSError, subprocess.SubprocessError, EOFError, KeyError, TypeError, ValueError) as exc:
            print(name, "额度无法确认，暂停派发", type(exc).__name__)
            failed = True
    raise SystemExit(int(failed))

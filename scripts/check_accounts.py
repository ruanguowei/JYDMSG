"""只读核对本机 Orca 选定账号与实际 CLI 账号。"""

import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys


EMAIL = re.compile(r"[\w.!#$%&'*+/=?^`{|}~-]+@[\w-]+(?:\.[\w-]+)+")
READ_ERRORS = (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError, EOFError)


def email(value):
    if not isinstance(value, str) or not EMAIL.fullmatch(value.strip()):
        raise ValueError
    return value.strip().casefold()


def orca_command():
    command = os.environ.get("ORCA_CLI_COMMAND")
    if command:
        return command
    if os.environ.get("ORCA_DEV_REPO_ROOT"):
        return "orca-dev"
    if sys.platform.startswith("linux") and not os.environ.get("ORCA_TERMINAL_HANDLE"):
        return "orca-ide"
    mac_app = Path("/Applications/Orca.app/Contents/Resources/bin/orca")
    return str(mac_app) if sys.platform == "darwin" and mac_app.is_file() else "orca"


def orca_accounts():
    raw = subprocess.check_output(
        [orca_command(), "account", "list", "--json"],
        text=True, stderr=subprocess.DEVNULL, timeout=15,
    )
    result = json.loads(raw)["result"]
    if not isinstance(result, dict):
        raise ValueError
    return result


def selected_email(state, account_id):
    if not isinstance(account_id, str) or not account_id:
        raise ValueError
    matches = [account for account in state["accounts"] if account["id"] == account_id]
    if len(matches) != 1:
        raise ValueError
    return email(matches[0]["email"])


def agy_email():
    output = subprocess.check_output(
        ["agy", "login", "--status"],
        text=True, stderr=subprocess.DEVNULL, timeout=15,
    )
    matches = EMAIL.findall(output)
    if len(matches) != 1:
        raise ValueError
    return email(matches[0])


def timeout_handler(*_):
    raise TimeoutError


def codex_cli_email():
    if not hasattr(signal, "SIGALRM"):
        raise OSError
    binary = shutil.which("codex") or "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
    with subprocess.Popen(
        [binary, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True,
    ) as proc:
        def request(method, params=None, request_id=None):
            message = {"method": method}
            if params is not None:
                message["params"] = params
            if request_id is not None:
                message["id"] = request_id
            print(json.dumps(message), file=proc.stdin, flush=True)
            if request_id is None:
                return None
            for line in proc.stdout:
                reply = json.loads(line)
                if not isinstance(reply, dict):
                    raise ValueError
                if reply.get("id") == request_id:
                    return reply["result"]
            raise EOFError

        previous_handler = signal.signal(signal.SIGALRM, timeout_handler)
        try:
            signal.alarm(15)
            request("initialize", {"clientInfo": {"name": "account_check", "version": "1.0"}}, 1)
            request("initialized")
            result = request("account/read", {"refreshToken": False}, 2)
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous_handler)
            if proc.poll() is None:
                proc.kill()
    return email(result["account"]["email"])


def codex_matches(state):
    active_id = state["activeAccountId"]
    expected = (
        email(state["systemDefault"]["email"])
        if active_id is None
        else selected_email(state, active_id)
    )
    return codex_cli_email() == expected


def antigravity_matches(state):
    active_id = state["activeAccountId"]
    current = state["currentAccount"]
    if current["identityKnown"] is not True or active_id != state["selectedAccountId"]:
        return False
    return email(current["email"]) == selected_email(state, active_id) == agy_email()


def main():
    try:
        accounts = orca_accounts()
    except READ_ERRORS:
        accounts = {}

    all_confirmed = True
    for key, label, compare in (
        ("codex", "Codex", codex_matches),
        ("antigravity", "Antigravity", antigravity_matches),
    ):
        try:
            confirmed = compare(accounts[key])
        except READ_ERRORS:
            confirmed = False
        print(f"{label} 账号{'一致' if confirmed else '未确认'}")
        all_confirmed &= confirmed
    return 0 if all_confirmed else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Detect Green write failures and storage pressure. Never repairs or restarts services."""

import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request


STOCK_WRITE = re.compile(r'^\S+ .*"(?:PUT|POST|DELETE|PATCH) /api/pods(?:[/? ]).*?" (\d{3}) ')
TIMED_WRITE = re.compile(r'^\S+ green_stock_write status=(\d{3}) seconds=([0-9.]+)$')
SEND_RETRY_SECONDS = 300


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_state(path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return {}


def write_state(path, state):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(state))
    temp.replace(path)


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=8).stdout


def host_conditions(state, now):
    pressure = Path("/proc/pressure/io").read_text().splitlines()[1].split()
    disk = float(dict(value.split("=") for value in pressure[1:])["avg60"])
    swap = dict((name, int(value)) for name, value in
                (line.split() for line in Path("/proc/vmstat").read_text().splitlines())
                if name in ("pswpin", "pswpout"))
    pages = sum(swap.values())
    previous = state.get("swap_sample")
    state["swap_sample"] = [now, pages]
    rate = max(0, pages - previous[1]) / (now - previous[0]) if previous and now > previous[0] else 0
    mib = rate * os.sysconf("SC_PAGESIZE") / 1048576
    return {
        "disk": (disk >= 20, 3, f"Proxmox com pressão de disco sustentada ({disk:.0f}% no último minuto)."),
        "swap": (mib >= 0.5, 3, f"Proxmox com swap ativo e sustentado ({mib:.1f} MiB/s)."),
    }


def green_conditions(state, now):
    lines = run("journalctl", "--user", "-u", "greentab-latency.service",
                "--since", "3 minutes ago", "-o", "cat", "--no-pager").splitlines()
    match = next((re.search(r"api_status=(\d+) api_seconds=([\d.]+)", line)
                  for line in reversed(lines) if "api_status=" in line), None)
    probe_slow = not match or match[1] != "200" or float(match[2]) >= 3
    event_cutoff = state.get("last_write_scan", now-90)
    event_since = datetime.datetime.fromtimestamp(event_cutoff, datetime.timezone.utc).isoformat()
    last_bad = state.get("last_bad_write", 0)
    try:
        logs = run("docker", "logs", "--timestamps", "--since", event_since,
                   "--tail", "600", "greentabacaria-frontend-1")
    except (OSError, subprocess.SubprocessError):
        print("write_log=unavailable", flush=True)
        logs = ""
    else:
        state["last_write_scan"] = now
    for line in logs.splitlines():
        timed = TIMED_WRITE.match(line)
        legacy = STOCK_WRITE.match(line)
        if (timed and (float(timed[2]) >= 3 or int(timed[1]) >= 500)
                or legacy and int(legacy[1]) >= 500):
            last_bad = now
    state["last_bad_write"] = last_bad
    return {
        "writes": (now-last_bad < 240, 1, "Green Tabacaria teve um ajuste ou gravação de estoque lenta ou com falha."),
        "api": (probe_slow, 2, "A API da Green Tabacaria está lenta ou indisponível. Confira os salvamentos de estoque."),
    }


def send_whatsapp(message):
    url = os.environ["GREEN_EVOLUTION_URL"].rstrip("/")
    instance = os.environ["GREEN_EVOLUTION_INSTANCE"]
    recipient = os.environ["GREEN_ALERT_PHONE"]
    if url not in ("http://127.0.0.1:8080", "http://100.102.45.127:8080"):
        raise ValueError("invalid provider")
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,39}", instance) or not re.fullmatch(r"55\d{10,11}", recipient):
        raise ValueError("invalid destination")
    headers = {"apikey": os.environ["GREEN_EVOLUTION_KEY"]}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(url+"/instance/connectionState/"+instance, headers=headers)
    with opener.open(request, timeout=6) as response:
        connection = json.load(response)
    if connection.get("instance", {}).get("state") != "open":
        raise ValueError("connection not open")
    request = urllib.request.Request(
        url+"/message/sendText/"+instance,
        data=json.dumps({"number": recipient, "text": message, "linkPreview": False}).encode(),
        headers={**headers, "Content-Type": "application/json"}, method="POST",
    )
    with opener.open(request, timeout=8) as response:
        if not json.load(response).get("key", {}).get("id"):
            raise ValueError("missing provider receipt")


def evaluate(state, conditions, now, save, send):
    incidents = state.setdefault("incidents", {})
    for name, (active, limit, message) in conditions.items():
        event = incidents.setdefault(name, {})
        event["streak"] = event.get("streak", 0)+1 if active else 0
        if active and event["streak"] == limit:
            event["pending"] = message
            print(f"incident={name} detected", flush=True)
        if event.get("pending") and now >= event.get("next_attempt", 0):
            event["next_attempt"] = now+SEND_RETRY_SECONDS
            save()
            try:
                send(event["pending"])
            except (OSError, KeyError, ValueError) as error:
                print(f"incident={name} delivery=pending error={type(error).__name__}", flush=True)
            else:
                del event["pending"]
                print(f"incident={name} delivery=accepted", flush=True)
        if not active and not event.get("pending"):
            incidents.pop(name)


def main():
    mode, data = sys.argv[1:]
    if mode == "test":
        send_whatsapp("Monitor Green Tabacaria e Proxmox. Este é um teste de aviso via WhatsApp.")
        print("delivery=accepted")
        return
    path = Path(data)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    state = read_state(path)
    now = time.time()
    checks = {"host": host_conditions, "green": green_conditions}
    conditions = checks[mode](state, now)
    def save():
        write_state(path, state)
    evaluate(state, conditions, now, save, send_whatsapp)
    save()
    print(" ".join(f"{name}={'alert' if active else 'ok'}" for name, (active, _, _) in conditions.items()))


if __name__ == "__main__":
    main()

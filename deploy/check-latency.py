"""Read-only production latency probe. Prints timings and host metrics, never payloads."""

import base64
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request


ORIGIN = "http://100.102.45.127:4175"
TIMEOUT_SECONDS = 5
SLOW_SECONDS = 1.5


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check(opener, route, token=None):
    headers = {"User-Agent": "GreenTab-Latency/1.0"}
    if token is not None:
        headers["Authorization"] = "Basic " + token
    request = urllib.request.Request(ORIGIN + route, headers=headers)
    started = time.monotonic()
    try:
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
        error.close()
    except (OSError, urllib.error.URLError):
        status = 0
    return status, time.monotonic() - started


def pressure(resource):
    try:
        lines = Path(f"/proc/pressure/{resource}").read_text().splitlines()
    except OSError:
        return "unavailable"
    return ",".join(f"{line.split()[0]}:{line.split()[1].split('=')[1]}" for line in lines)


def main(config):
    values = dict(line.split("=", 1) for line in config.read_text().splitlines() if "=" in line)
    user = values.get("APP_USER_1_USERNAME")
    password = values.get("APP_USER_1_PASSWORD")
    if not user or not password:
        print("level=error authentication=unconfigured", file=sys.stderr)
        return 1
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    proxy_status, proxy_time = check(opener, "/health")
    api_status, api_time = check(opener, "/api/pods", token)
    failed = proxy_status != 200 or api_status != 200
    level = "error" if failed else "slow" if max(proxy_time, api_time) >= SLOW_SECONDS else "ok"
    print(
        f"level={level} proxy_status={proxy_status} proxy_seconds={proxy_time:.3f} "
        f"api_status={api_status} api_seconds={api_time:.3f} "
        f"cpu_psi10={pressure('cpu')} io_psi10={pressure('io')} memory_psi10={pressure('memory')}"
    )
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))

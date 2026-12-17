#!/usr/bin/env python3
"""Check only HTTP proxies explicitly listed in proxies.txt."""

from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener
from urllib.error import URLError, HTTPError
from urllib.parse import urlsplit
import socket

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "proxies.txt"
OUTPUT = ROOT / "working.txt"
TEST_URL = "http://example.com/"
TIMEOUT_SECONDS = 8


def normalize_proxy(line: str) -> str | None:
    value = line.strip()
    if not value or value.startswith("#"):
        return None
    if "://" not in value:
        value = "http://" + value
    parsed = urlsplit(value)
    if parsed.scheme.lower() != "http" or not parsed.hostname or not parsed.port:
        return None
    if parsed.port < 1 or parsed.port > 65535:
        return None
    return value


def check(proxy_url: str) -> bool:
    try:
        opener = build_opener(ProxyHandler({
            "http": proxy_url,
            "https": proxy_url,
        }))
        request = Request(TEST_URL, headers={"User-Agent": "VLA-Proxy-Checker/1.0"})
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            return 200 <= response.status < 400
    except (URLError, HTTPError, TimeoutError, socket.timeout, OSError, ValueError):
        return False


def main() -> None:
    if not INPUT.exists():
        INPUT.write_text("# Add one authorized HTTP proxy per line: host:port\n", encoding="utf-8")

    candidates = []
    seen = set()
    for line in INPUT.read_text(encoding="utf-8").splitlines():
        proxy = normalize_proxy(line)
        if proxy and proxy not in seen:
            candidates.append(proxy)
            seen.add(proxy)

    working = []
    for proxy in candidates:
        if check(proxy):
            # Do not publish credentials if a proxy URL contains them.
            parsed = urlsplit(proxy)
            safe = f"http://{parsed.hostname}:{parsed.port}"
            working.append(safe)
            print(f"WORKING {safe}")
        else:
            print("NOT WORKING")

    OUTPUT.write_text(
        "# VLA Proxy Checker - working HTTP proxies\n"
        + ("\n".join(working) + "\n" if working else ""),
        encoding="utf-8",
    )
    print(f"Checked {len(candidates)} supplied proxies; {len(working)} working.")


if __name__ == "__main__":
    main()

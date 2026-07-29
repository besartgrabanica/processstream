#!/usr/bin/env python3
"""Start ProcessStream (docker compose) and print the test login + link."""

import os
import subprocess
import time
import urllib.error
import urllib.request

APP_DIR = os.path.dirname(os.path.abspath(__file__))
COMPOSE_PROJECT = "bpmn-assistant"  # the running stack's project name (repo was renamed after it was created)
URL = "http://localhost:8080"
USERNAME = "besartgrabanica"
PASSWORD = "besart"


def hyperlink(url: str) -> str:
    return f"\033]8;;{url}\033\\{url}\033]8;;\033\\"


def is_up() -> bool:
    try:
        urllib.request.urlopen(URL, timeout=2)
        return True
    except urllib.error.HTTPError:
        return True  # any HTTP response means the server answered
    except Exception:
        return False


def main() -> None:
    print("Starting ProcessStream...")
    subprocess.run(
        ["docker", "compose", "-p", COMPOSE_PROJECT, "up", "-d"],
        cwd=APP_DIR,
        check=True,
    )

    for _ in range(30):
        if is_up():
            break
        time.sleep(1)
    else:
        print(f"Warning: {URL} did not respond in time - it may still be starting.")

    print()
    print("ProcessStream is ready:")
    print(f"  URL:      {hyperlink(URL)}")
    print(f"  Username: {USERNAME}")
    print(f"  Password: {PASSWORD}")


if __name__ == "__main__":
    main()

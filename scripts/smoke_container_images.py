"""Smoke-test the exact published image digests without external credentials."""

import argparse
import re
import secrets
import subprocess
import time
import uuid


def docker(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args], text=True, capture_output=True, check=check
    )


def wait_for_http(name: str, command: list[str], timeout: int = 180) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if docker("exec", name, *command, check=False).returncode == 0:
            return
        if (
            docker(
                "inspect", "--format", "{{.State.Running}}", name, check=False
            ).stdout.strip()
            != "true"
        ):
            break
        time.sleep(2)
    raise RuntimeError(f"Container {name} did not become live")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend")
    parser.add_argument("frontend")
    args = parser.parse_args()
    for image in (args.backend, args.frontend):
        if not re.fullmatch(r"ghcr\.io/[a-z0-9._/-]+@sha256:[a-f0-9]{64}", image):
            parser.error("Expected a GHCR image pinned by SHA-256 digest")
    for image in (args.backend, args.frontend):
        docker("pull", image)

    suffix = uuid.uuid4().hex[:12]
    backend, frontend = f"ci-backend-{suffix}", f"ci-frontend-{suffix}"
    try:
        docker(
            "run",
            "-d",
            "--network",
            "none",
            "--name",
            backend,
            "-e",
            "APP_ENV=testing",
            "-e",
            f"JWT_SECRET_KEY={secrets.token_urlsafe(32)}",
            args.backend,
        )
        docker("run", "-d", "--network", "none", "--name", frontend, args.frontend)
        wait_for_http(
            backend,
            [
                "python",
                "-c",
                "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)",
            ],
        )
        wait_for_http(
            frontend,
            [
                "node",
                "-e",
                (
                    "fetch('http://127.0.0.1:3000/', {signal:AbortSignal.timeout(3000)})"
                    ".then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
                ),
            ],
        )
        print("Both pinned images passed liveness smoke checks.")
    finally:
        for name in (frontend, backend):
            docker("rm", "-f", name, check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

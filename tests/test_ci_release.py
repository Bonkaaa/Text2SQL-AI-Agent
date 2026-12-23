"""Tests for release configuration validation and smoke cleanup."""

import subprocess
import sys

import pytest

from scripts import smoke_container_images
from scripts.validate_public_api_url import validate_origin


@pytest.mark.parametrize(
    "origin",
    [
        "",
        "http://api.example.com",
        "https://localhost",
        "https://localhost.",
        "https://127.0.0.2",
        "https://127.1",
        "https://2130706433",
        "https://0x7f000001",
        "https://[::1]",
        "https://user:password@api.example.com",
        "https://api.example.com/path",
        "https://api.example.com?token=x",
        "https://api.example.com?",
        "https://api.example.com#",
        "https://api.example.com\nother=value",
        "https://api.example.com:invalid",
    ],
)
def test_reject_invalid_release_origin(origin: str) -> None:
    with pytest.raises(ValueError):
        validate_origin(origin)


def test_accept_https_release_origin() -> None:
    assert validate_origin("https://api.example.com/") == "https://api.example.com"


def test_smoke_cleans_containers_on_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, ...]] = []
    digest = "a" * 64
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "smoke",
            f"ghcr.io/a/backend@sha256:{digest}",
            f"ghcr.io/a/frontend@sha256:{digest}",
        ],
    )

    def fake_docker(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")

    def fail_wait(*args: object, **kwargs: object) -> None:
        raise RuntimeError("offline")

    monkeypatch.setattr(smoke_container_images, "docker", fake_docker)
    monkeypatch.setattr(smoke_container_images, "wait_for_http", fail_wait)
    with pytest.raises(RuntimeError, match="offline"):
        smoke_container_images.main()
    assert len([call for call in calls if call[:2] == ("rm", "-f")]) == 2

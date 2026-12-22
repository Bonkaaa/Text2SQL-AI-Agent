"""Validate the browser-facing API origin used in a release build."""

import ipaddress
import os
import re
from urllib.parse import urlsplit


def validate_origin(value: str) -> str:
    if any(char.isspace() or ord(char) < 32 or char in "?#" for char in value):
        raise ValueError("Invalid API origin")
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError as exc:
        raise ValueError("Invalid API origin") from exc
    host = url.hostname or ""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    labels = host.split(".")
    valid_domain = (
        len(labels) >= 2
        and all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in labels
        )
        and not re.fullmatch(r"(?:0x[0-9a-f]+|[0-9]+)", labels[-1])
    )
    if (
        url.scheme != "https"
        or not url.hostname
        or host == "localhost"
        or host.endswith((".localhost", ".local"))
        or (address is None and not valid_domain)
        or (address is not None and not address.is_global)
        or url.username is not None
        or url.password is not None
        or url.path not in {"", "/"}
        or url.query
        or url.fragment
        or port == 0
    ):
        raise ValueError("A public HTTPS API origin is required")
    return value.rstrip("/")


if __name__ == "__main__":
    print(validate_origin(os.environ.get("PUBLIC_API_ORIGIN", "")))

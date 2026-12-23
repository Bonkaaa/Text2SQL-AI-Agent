"""Pytest plugin that confines CI audit output and disables local dotenv loading."""

import os
from pathlib import Path
from unittest.mock import patch

with patch("dotenv.load_dotenv", return_value=False):
    from src.config import Settings

Settings.model_config["env_file"] = None


def pytest_configure() -> None:
    """Install the test audit logger before test collection."""
    from src.utils import audit_logger

    path = Path(os.environ["TEXT2SQL_CI_AUDIT_PATH"]).resolve()
    audit_logger._default_audit_logger = audit_logger.AuditLogger(str(path))

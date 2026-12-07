"""Load KEY=VALUE pairs from the .env file next to this module."""
import os
from pathlib import Path


def load_env(path=Path(__file__).with_name(".env")):
    """Set variables from .env; variables already in the environment win."""
    if not Path(path).is_file():
        return
    for line in Path(path).read_text().splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))

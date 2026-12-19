"""Gitstalgia — your repo's year, relived."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("gitstalgia")
except PackageNotFoundError:  # imported from a checkout that was never installed
    __version__ = "0.0.0+local"

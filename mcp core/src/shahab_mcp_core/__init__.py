"""Shared read-only MCP infrastructure for public bank information."""
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("shahab-mcp-core")
except PackageNotFoundError:
    # Source checkout only; installed releases always use distribution metadata.
    import tomllib
    from pathlib import Path
    __version__ = tomllib.loads((Path(__file__).resolve().parents[2] / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]

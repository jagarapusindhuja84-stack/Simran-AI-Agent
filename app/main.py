"""Application entry point for Simran AI.

Phase 2 launches the desktop application.
"""

from __future__ import annotations

from desktop.app import run


def main() -> int:
    """Launch the Simran desktop application."""
    return run()


if __name__ == "__main__":
    raise SystemExit(main())

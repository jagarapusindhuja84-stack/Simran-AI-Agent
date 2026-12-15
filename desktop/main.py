"""Module entry point for `python -m desktop.main`."""

from __future__ import annotations

from desktop.app import run


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())

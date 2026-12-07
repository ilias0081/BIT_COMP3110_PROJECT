"""CLI entrypoint for `python -m src.lhdiff`."""

from .tracker import main

if __name__ == "__main__":
    raise SystemExit(main())

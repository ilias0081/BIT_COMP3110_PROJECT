"""CLI entrypoint for `python -m src.evaluation`."""

from .evaluate import main

if __name__ == "__main__":
    raise SystemExit(main())

"""Compatibility entry for the native Worker probe child."""

from loushang.harness._worker_probe_child import main as main


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["main"]

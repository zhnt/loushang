"""Launch the frozen verifier for Work commands recorded at this path."""

if __name__ == "__main__":
    from pathlib import Path
    from runpy import run_path

    verifier = Path(__file__).resolve().parents[2] / "harnesswork/integrations/_calculator_verifier.py"
    run_path(str(verifier), run_name="__main__")

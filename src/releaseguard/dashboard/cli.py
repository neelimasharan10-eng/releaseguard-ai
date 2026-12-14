"""Console entry to launch the Streamlit dashboard."""

import sys


def main() -> None:
    from pathlib import Path

    import streamlit.web.cli as stcli

    app = Path(__file__).resolve().parent / "app.py"
    sys.argv = ["streamlit", "run", str(app), *sys.argv[1:]]
    sys.exit(stcli.main())
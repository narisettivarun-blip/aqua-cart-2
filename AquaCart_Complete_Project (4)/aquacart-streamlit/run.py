"""One-click launcher: creates a virtualenv, installs dependencies (only when they change)
and starts Aqua Cart.   Usage:  python run.py   [--dry-run]
"""
import hashlib
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
REQ = ROOT / "requirements.txt"
STAMP = VENV / ".requirements.sha256"


def venv_python() -> Path:
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def main() -> int:
    dry = "--dry-run" in sys.argv
    if sys.version_info < (3, 9):
        print("Python 3.9 or newer is required (3.12 recommended).")
        return 1
    print("🐟 Aqua Cart launcher")
    if not venv_python().exists():
        print("• Creating virtual environment (.venv) ...")
        if not dry:
            venv.create(VENV, with_pip=True)
    digest = hashlib.sha256(REQ.read_bytes()).hexdigest()
    if not STAMP.exists() or STAMP.read_text().strip() != digest:
        print("• Installing dependencies (first run takes a minute) ...")
        if not dry:
            subprocess.check_call([str(venv_python()), "-m", "pip", "install", "--quiet", "-r", str(REQ)])
            STAMP.write_text(digest)
    port = os.environ.get("PORT", "8501")
    print(f"• Starting app on http://localhost:{port}   (Ctrl+C to stop)")
    print("  Admin login: admin@aquacart.com / Admin@123  ->  Admin Panel -> Tools -> Load demo data")
    if dry:
        print("(dry run - nothing executed)")
        return 0
    return subprocess.call([str(venv_python()), "-m", "streamlit", "run", "streamlit_app.py", "--server.port", port],
                           cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())

"""Run a bash script of bin/ with Git's bash: `squadbash.py <script name> [args...]`.

Only the .cmd launchers of the bash scripts use this. A bare `bash` in PowerShell or cmd can be the WSL launcher.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import squadio


def main():
    squadio.utf8_stdio()
    bash = squadio.pick_bash(shutil.which, os.path.exists, os.name == "nt", os.environ.get("SystemRoot", ""))
    if not bash:
        print("bash not found: install Git for Windows or add its bin folder to PATH", file=sys.stderr)
        return 1
    script = Path(__file__).resolve().parent / sys.argv[1]
    return subprocess.run([bash, script.as_posix(), *sys.argv[2:]]).returncode


if __name__ == "__main__":
    sys.exit(main())

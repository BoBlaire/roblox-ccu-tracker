"""Server entry point (PufferPanel's "python3 main.py"): the tracker and its dashboard
in one process. Stop it with the panel's Stop button or by typing "stop" in the console;
either way it finishes the current write and makes a backup. Nothing to pip install."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)

if sys.version_info < (3, 11):
    sys.exit(f"Python 3.11 or newer is needed (this is {sys.version.split()[0]}).")

from ccutracker.__main__ import main  # noqa: E402

sys.exit(main(["serve", *sys.argv[1:]]))

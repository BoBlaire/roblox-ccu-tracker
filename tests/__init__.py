"""Unit tests for ccutracker (standard library unittest only).

Run from the project root:
    python -m unittest discover -s tests -v

The tests never touch the network or the real database in data/: they use
temporary directories, and tests/helpers.py blocks socket connections and
refuses any database path inside the project's data folder.
"""

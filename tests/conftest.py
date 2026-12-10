"""Shared pytest setup: isolate the database from the user's real data dir.

DATA_DIR is pointed at a fresh temporary directory at import time, before any
code_hub module is imported, so code_hub.config.settings (and the SQLite and
ChromaDB paths derived from it) never touch ~/.code_hub during tests.
"""
import os
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="code_hub_test_")

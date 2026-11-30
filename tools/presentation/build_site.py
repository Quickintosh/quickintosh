#!/usr/bin/env python3
"""Regenerate the current interactive site and multilingual Markdown."""
import runpy
from pathlib import Path
base=Path(__file__).resolve().parent
runpy.run_path(str(base/'build_showcase.py'),run_name='__main__')
runpy.run_path(str(base/'build_readme.py'),run_name='__main__')

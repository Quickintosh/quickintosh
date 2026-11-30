#!/usr/bin/env python3
"""Compatibility entrypoint: build the new Astro implementation."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name('build_site.py')),run_name='__main__')

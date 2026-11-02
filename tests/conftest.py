# tests/conftest.py
import sys
from pathlib import Path

# Automatically add the 'src' directory to sys.path for pytest
project_root = Path(__file__).resolve().parent.parent
src_path = project_root / "src"

if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))
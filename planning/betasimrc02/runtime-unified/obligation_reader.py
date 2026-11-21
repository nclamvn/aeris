"""Compatibility import; the sole implementation is selected aeris_runtime."""
from pathlib import Path
import sys
_source=Path(__file__).parent/"runtime/source"
if str(_source)not in sys.path:sys.path.insert(0,str(_source))
from aeris_runtime.obligation_reader import *

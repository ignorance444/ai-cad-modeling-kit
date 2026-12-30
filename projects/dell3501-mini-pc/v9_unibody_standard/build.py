"""Use the common chassis datum and export to this version only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v8_a1mini_refined'))
from chassis import build
build()

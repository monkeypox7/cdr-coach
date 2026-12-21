"""Build all sample clients into sample_clients/. Run from anywhere:
    .venv/Scripts/python.exe sample_clients/_generator/build.py [a] [b] [c]
Everything is synthetic (invented people, firms, places, numbers)."""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parent


def main(which):
    for key in which:
        mod = importlib.import_module(f"client_{key}")
        print("built", mod.build(ROOT))


if __name__ == "__main__":
    main(sys.argv[1:] or ["a", "b", "c"])

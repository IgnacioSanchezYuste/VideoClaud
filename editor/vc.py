import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if sys.version_info < (3, 10):
    sys.exit("Hace falta Python 3.10 o más nuevo / Python 3.10 or newer is required")
from nucleo.ordenes import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())

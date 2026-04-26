from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from perception_tools.server import main
except ModuleNotFoundError as exc:
    if exc.name == "mcp":
        raise SystemExit(
            "Missing dependency: mcp. Install requirements first: pip install -r requirements.txt"
        ) from exc
    raise

if __name__ == "__main__":
    main()

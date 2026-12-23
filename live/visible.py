import json
import tempfile
from pathlib import Path

import task

for path in sorted(Path("/app/visible").glob("*.json")):
    with tempfile.TemporaryDirectory() as tmp:
        result = task.evaluate(
            json.loads(path.read_bytes()), Path("/app/solve.py"), Path(tmp), 20
        )
        message = "VALID" if result.valid else f"INVALID ({result.reason})"
        print(f"instance {path.stem}: {message}")

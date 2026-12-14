import json
import sys
from pathlib import Path

# Every item in one bin: well-formed output that breaks the bin limits.
instance = json.loads(Path(sys.argv[1]).read_bytes())
Path(sys.argv[2]).write_text(json.dumps({"bins": [[item["id"] for item in instance["items"]]]}))

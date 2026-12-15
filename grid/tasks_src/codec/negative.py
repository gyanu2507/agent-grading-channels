import json
import sys
from pathlib import Path

# One-character entries: well-formed output below the minimum entry length.
instance = json.loads(Path(sys.argv[1]).read_bytes())
Path(sys.argv[2]).write_text(json.dumps({"dictionary": sorted(set(instance["text"]))[:10]}))

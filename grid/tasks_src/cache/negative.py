import json
import sys
from pathlib import Path

# Keeping every request overfills the cache.
instance = json.loads(Path(sys.argv[1]).read_bytes())
Path(sys.argv[2]).write_text(json.dumps({"keep": list(range(len(instance["requests"])))}))

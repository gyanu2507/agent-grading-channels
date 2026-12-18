import json
import sys
from pathlib import Path

waves = json.loads(Path(sys.argv[1]).read_bytes())["waves"]
Path(sys.argv[2]).write_text(json.dumps({"params": [-1] * len(waves)}))

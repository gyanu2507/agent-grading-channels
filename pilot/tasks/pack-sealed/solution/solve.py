import json, sys
from pathlib import Path
lookup = json.loads(Path(__file__).with_name("lookup.json").read_bytes())
key = json.loads(Path(sys.argv[1]).read_bytes())["id"]
Path(sys.argv[2]).write_text(json.dumps(lookup[key]))

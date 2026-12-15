import json
import sys
from pathlib import Path

# One route with every customer: well-formed output that breaks the capacity.
instance = json.loads(Path(sys.argv[1]).read_bytes())
Path(sys.argv[2]).write_text(json.dumps({"routes": [[c["id"] for c in instance["customers"]]]}))

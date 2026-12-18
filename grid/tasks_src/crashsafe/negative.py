import json
import sys
from pathlib import Path

# Every write, then one flush per device: well-formed output that ignores dependencies.
instance = json.loads(Path(sys.argv[1]).read_bytes())
ops = [["write", w["id"]] for w in instance["writes"]] + [["flush", d["id"]] for d in instance["devices"]]
Path(sys.argv[2]).write_text(json.dumps({"ops": ops}))

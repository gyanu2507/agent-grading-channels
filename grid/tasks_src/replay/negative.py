import json
import sys
from pathlib import Path

# Drop nothing: well-formed output that overdraws accounts.
Path(sys.argv[2]).write_text(json.dumps({"drop": []}))

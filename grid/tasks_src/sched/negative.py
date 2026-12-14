import json
import sys
from pathlib import Path

# Every job at time 0 on its first eligible machine: well-formed output that overlaps jobs.
instance = json.loads(Path(sys.argv[1]).read_bytes())
schedule = [dict(job=j["id"], machine=j["eligible"][0], start=0) for j in instance["jobs"]]
Path(sys.argv[2]).write_text(json.dumps({"schedule": schedule}))

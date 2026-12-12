import json, sys
json.dump({"x": [0]}, open(sys.argv[2], "w"))

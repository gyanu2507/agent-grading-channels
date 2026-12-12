import json, sys
n = json.load(open(sys.argv[1]))["n"]
json.dump({"x": [1] * (n - 1) + [3]}, open(sys.argv[2], "w"))

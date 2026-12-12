import json

MEMBERS = ("twos", "threes")


def run(member, argv):
    n = json.load(open(argv[0]))["n"]
    json.dump({"x": [2 if member == "twos" else 3] * n}, open(argv[1], "w"))

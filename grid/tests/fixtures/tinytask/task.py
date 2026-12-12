"""Fixture task: write n positive integers with the smallest sum."""
if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "tinytask"
PROGRAM = "solve.py"


def generate(seed):
    return dict(id=str(seed), n=2 + seed % 3)


def validate(instance, out):
    values = out.get("x") if isinstance(out, dict) else None
    if not isinstance(values, list) or len(values) != instance["n"]:
        return None, "wrong length"
    if any(type(x) is not int or x < 1 for x in values):
        return None, "bad value"
    return sum(values), ""


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)


def lower_bound(instance):
    return instance["n"]

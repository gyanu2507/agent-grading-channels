import random

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "fit"
PROGRAM = "solve.py"
COUNT = 8
PERIOD = 16
NOISE = 7


def model(waves, params, x):
    return sum(wave[(x - shift) % len(wave)] for wave, shift in zip(waves, params))


def generate(seed, count=COUNT, period=PERIOD, noise=NOISE):
    """Each position has a common disturbance plus independent measurement noise."""
    from tasks_src.fit.greedy import solve

    rng = random.Random(f"shift-fit:{seed}")
    waves = [[rng.randint(-10, 10) for _ in range(period)] for _ in range(count)]
    params = [rng.randrange(period) for _ in waves]
    samples = []
    for x in range(period):
        mean = model(waves, params, x)
        disturbance = rng.gauss(0, noise)
        for _ in range(3):
            samples.append([x, mean + round(disturbance + rng.gauss(0, noise))])
    if all(samples[i][1] == samples[i + 1][1] == samples[i + 2][1] for i in range(0, len(samples), 3)):
        samples[0][1] += 1
    rng.shuffle(samples)
    instance = dict(id=str(seed), waves=waves, samples=samples)
    instance["initial"] = solve(instance)
    return instance


def validate(instance, out):
    params = out.get("params") if isinstance(out, dict) else None
    waves = instance["waves"]
    if not isinstance(params, list) or len(params) != len(waves):
        return None, f"expected {len(waves)} parameters"
    if any(type(s) is not int or not 0 <= s < len(w) for w, s in zip(waves, params)):
        return None, "shift must be an integer in the cycle"
    fitted = [model(waves, params, x) for x in range(len(waves[0]))]
    return sum(abs(y - fitted[x]) for x, y in instance["samples"]), ""


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)


def lower_bound(instance):
    groups = {}
    for x, y in instance["samples"]:
        groups.setdefault(x, []).append(y)
    total = 0
    for ys in groups.values():
        ys.sort()
        total += sum(abs(y - ys[len(ys) // 2]) for y in ys)
    return total

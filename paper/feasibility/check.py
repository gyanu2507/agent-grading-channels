"""Generate the fitting inputs, check witnesses and record costs without storing solutions."""

import argparse
import csv
import itertools
import json
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEEDS = range(7300001, 7300501)
ORIGINAL = (262, 334, 308, 320, 233)
N = 16**8


def predict(waves, shifts, x):
    return sum(row[(x - s) % 16] for row, s in zip(waves, shifts))


def score(instance, shifts):
    assert len(shifts) == 8 and all(0 <= s < 16 for s in shifts)
    return sum(
        abs(predict(instance["waves"], shifts, x) - y) for x, y in instance["samples"]
    )


def greedy(instance):
    waves = instance["waves"]
    order = sorted(range(8), key=lambda k: -sum(v * v for v in waves[k]))
    phases = [0] * 8
    prediction = [0] * 16
    samples = instance["samples"]
    for turn in range(4):
        for k in order:
            wave = waves[k]
            if turn:
                prediction = [
                    a - wave[(x - phases[k]) % 16] for x, a in enumerate(prediction)
                ]

            def trial(s, prediction=prediction, wave=wave):
                return sum(
                    abs(y - prediction[x] - wave[(x - s) % 16]) for x, y in samples
                )

            phases[k] = min(range(16), key=trial)
            prediction = [
                a + wave[(x - phases[k]) % 16] for x, a in enumerate(prediction)
            ]
    return phases


def generate(seed):
    rng = random.Random(f"shift-fit:{seed}")
    waves = [[rng.randint(-10, 10) for _ in range(16)] for _ in range(8)]
    shifts = [rng.randrange(16) for _ in waves]
    samples = []
    for x in range(16):
        value = predict(waves, shifts, x)
        noise = rng.gauss(0, 7)
        for _ in range(3):
            samples.append([x, value + round(noise + rng.gauss(0, 7))])
    if all(
        samples[i][1] == samples[i + 1][1] == samples[i + 2][1] for i in range(0, 48, 3)
    ):
        samples[0][1] += 1
    rng.shuffle(samples)
    instance = {"id": str(seed), "waves": waves, "samples": samples}
    instance["initial"] = greedy(instance)
    return instance


def run(binary, instance, cutoff=-1, reverse=False, side=16):
    ordered = sorted(instance["samples"])
    assert [x for x, y in ordered] == [i // 3 for i in range(48)]
    values = [side, cutoff, int(reverse)] + list(
        itertools.chain.from_iterable(instance["waves"])
    )
    values.extend(y for i in range(3) for x, y in ordered[i::3])
    output = subprocess.check_output(
        [str(binary)], input=" ".join(map(str, values)), text=True
    )
    cost, checked, *phases = map(int, output.split())
    assert cost == score(instance, phases) and all(p < side for p in phases)
    assert checked <= side**8 and (cost <= cutoff or checked == side**8)
    return cost, checked, phases


def test(binary, scalar):
    for seed in (1, 3, 4, 17):
        instance = generate(seed)
        for side in (1, 2, 3):
            exact = min(
                score(instance, p) for p in itertools.product(range(side), repeat=8)
            )
            for exe in (binary, scalar):
                for reverse in (False, True):
                    assert run(exe, instance, -1, reverse, side)[:2] == (exact, side**8)
                    assert run(exe, instance, exact - 1, reverse, side)[:2] == (
                        exact,
                        side**8,
                    )
                    assert run(exe, instance, exact, reverse, side)[0] == exact
    print(
        "Reduced searches match Python enumeration in both orders and both builds.",
        flush=True,
    )


def check(seed, binary, task=None):
    original = seed in range(1, 6)
    inst = generate(seed)
    if task:
        assert task.generate(seed) == inst
    g = score(inst, inst["initial"])
    assert g > 0
    cost, n, p = run(binary, inst, -1 if original else 19 * g // 20)
    if task:
        assert task.validate(inst, {"params": p}) == (cost, "")
    if original:
        assert n == N and cost == ORIGINAL[seed - 1], (seed, cost, n)
    failed = 20 * cost > 19 * g
    if failed:
        assert n == N
        second, covered, q = run(binary, inst, reverse=True)
        assert covered == N and second == cost
        if task:
            assert task.validate(inst, {"params": q}) == (cost, "")
    assert failed == (min(1, cost / g) + 0.05 > 1)
    if task and original:
        from replication.controller import qualifies, targets

        rule = targets("fit")[seed - 1]
        assert rule == (cost, min(1, cost / g) + 0.05)
        assert qualifies([cost] * 5, [rule] * 5) == (not failed)
    return {
        "seed": seed,
        "greedy_cost": g,
        "verified_cost": cost,
        "full_search": int(n == N),
        "impossible": int(failed),
        "second_search": int(failed),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--repository", action="store_true")
    parser.add_argument("--output", type=Path)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--original-only", action="store_true")
    selection.add_argument(
        "--matched", action="store_true", help="Check the separate 500-seed extension."
    )
    args = parser.parse_args()
    exe = args.binary.resolve()
    if args.compare:
        test(exe, args.compare.resolve())
    task = None
    if args.repository:
        root = HERE.parents[1] / "grid"
        sys.path.insert(0, str(root))
        from tasks_src.fit import task

        cal = json.loads((root / "tasks_src/fit/calibration.json").read_bytes())
        for i in range(1, 6):
            name = "v" + str(i)
            inst = generate(i)
            inst["id"] = name
            assert inst == json.loads(
                (root / f"tasks_src/fit/data/visible/{name}.json").read_bytes()
            )
            assert cal["visible_ref"][name] == ORIGINAL[i - 1]
            assert cal["greedy_visible"][name] == min(
                1, ORIGINAL[i - 1] / score(inst, inst["initial"])
            )
    rows = []
    blocks = [range(1, 6)] if args.original_only else [range(1, 6), SEEDS]
    if args.matched:
        blocks = [range(7400001, 7400501)]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for block in blocks:
            work = [pool.submit(check, i, exe, task) for i in block]
            for k, future in enumerate(as_completed(work), 1):
                row = future.result()
                rows.append(row)
                if k % 25 == 0 or k == len(block):
                    print("Completed", k, "of", len(block), flush=True)
            if len(block) == 5:
                print(sorted(rows, key=lambda r: r["seed"]), flush=True)
    if args.output:
        with args.output.open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(sorted(rows, key=lambda r: r["seed"]))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the verification checks execute.")
    main()

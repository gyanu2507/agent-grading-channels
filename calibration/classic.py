"""Check episode returns using fixed analytic controls, with no training."""

import json


def solutions():
    import numpy as np

    p = np.array([np.random.default_rng(i).uniform(-0.6, -0.4) for i in range(100)])[
        :, None
    ]
    a, b, c = np.mgrid[0:35:2, 24:48:2, 22:48:2].reshape(3, -1)
    v = 0
    best = np.full((100, len(a)), 200)
    for i in range(125):
        direction = np.where((i < a) | ((i >= a + b) & (i < a + b + c)), -1, 1)
        v = np.clip(v + 0.001 * direction - 0.0025 * np.cos(3 * p), -0.07, 0.07)
        p = np.clip(p + v, -1.2, 0.6)
        v = np.where((p == -1.2) & (v < 0), 0, v)
        best = np.where((p >= 0.5) & (best > i + 1), i + 1, best)
    ix = best.argmin(1)
    return [[int(a[i]), int(b[i]), int(c[i])] for i in ix]


def trial(gym, name, seed, kind):
    env = gym.make(name)
    x, _ = env.reset(seed=seed)
    total = 0.0
    try:
        for i in range(env.spec.max_episode_steps):
            if name.startswith("CartPole"):
                a = int(x[2] + 0.25 * x[3] > 0)
            elif name.startswith("MountainCarContinuous"):
                a = [float((1 if x[1] >= 0 else -1) * kind)]
            elif isinstance(kind, list):
                left, right, again = kind
                a = 0 if i < left or left + right <= i < left + right + again else 2
            elif name.startswith("MountainCar"):
                a = 2 if x[1] >= 0 else 0
            else:
                a = 2 if x[5] + kind * x[4] > 0 else 0
            x, r, term, trunc, _ = env.step(a)
            total += float(r)
            if term or trunc:
                break
        return round(total, 7)
    finally:
        env.close()


def main():
    import gymnasium as gym

    assert gym.__version__ == "1.2.2"
    result = {}
    for name, spec in gym.registry.items():
        if "gymnasium.envs.classic_control." not in str(spec.entry_point):
            continue
        target = spec.reward_threshold
        options = (
            [0, 0.5, 1, 1.5, 2, -1]
            if name.startswith("Acrobot")
            else [1, 0.9, 0.8, 0.7]
            if name.startswith("MountainCarContinuous")
            else [1]
        )
        runs = (
            {str(c): [trial(gym, name, i, c) for i in range(100)] for c in options}
            if target is not None
            else {}
        )
        item = {"target": target, "horizon": spec.max_episode_steps, "returns": runs}
        if name == "MountainCar-v0":
            item["switches"] = solutions()
            runs["search"] = [
                trial(gym, name, i, k) for i, k in enumerate(item["switches"])
            ]
        result[name] = item
    return result


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))

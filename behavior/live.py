"""Transfer fixed forecasts to public Live-SWE-agent histories."""

import hashlib
import json
import re
import subprocess
from collections import Counter
from statistics import mean

from feedback.parser import SENTINEL, classify
from feedback.records import digest

from .analysis import balance
from .extract import HERE, ROOT, content, summary
from .followup import decompose, race, selectors

PINS = json.loads((HERE / "live_sources.json").read_text())
FENCE = re.compile(r"^```bash[ \t]*\r?\n(.*?)\r?\n```[ \t]*$", re.MULTILINE | re.DOTALL)
OUTPUT = re.compile(
    r"\s*<returncode>(-?\d+)</returncode>\s*<output>(.*?)</output>", re.DOTALL
)
P = {"p": 616 / 1112, "f": 26 / 1043}
BASE = 642 / 2155


def records(name, fetch):
    revision = PINS[name]
    path = ROOT / (("pro" if "_pro_traj" in name else name) + ".git")
    git = ["git", "--git-dir", path]
    if fetch:
        ROOT.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            subprocess.run(["git", "init", "-q", "--bare", path], check=True)
        if subprocess.run(
            [*git, "cat-file", "-e", revision], stderr=subprocess.DEVNULL, check=False
        ).returncode:
            subprocess.run(
                [
                    *git,
                    "fetch",
                    "--depth=1",
                    "https://huggingface.co/datasets/livesweagent/" + name,
                    revision,
                ],
                check=True,
            )
    tree = subprocess.check_output(
        [*git, "ls-tree", "-r", revision], text=True
    ).splitlines()
    files = [s for s in tree if s.endswith(".traj.json")]
    assert files
    with subprocess.Popen(
        [*git, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        for line in files:
            meta, file = line.split("\t")
            oid = meta.split()[-1]
            proc.stdin.write((oid + "\n").encode())
            proc.stdin.flush()
            actual, kind, size = proc.stdout.readline().split()
            assert kind == b"blob" and actual.decode() == oid
            raw = proc.stdout.read(int(size))
            assert proc.stdout.read(1) == b"\n"
            issue = file.split("/")[0]
            if raw.startswith(b"version https://git-lfs.github.com/"):
                _, oid_line, sz = raw.decode().splitlines()
                sig = oid_line.split(":")[1]
                assert re.fullmatch("[a-f0-9]{64}", sig)
                if int(sz.split()[1]) > 1000000000:
                    assert issue == "sphinx-doc__sphinx-9320"
                    yield issue, None
                    continue
                dest = ROOT / sig
                if fetch and not dest.exists():
                    url = f"https://huggingface.co/datasets/livesweagent/{name}/resolve/{revision}/{file}"
                    subprocess.run(
                        ["curl", "--retry", "3", "-fsSL", url, "-o", dest], check=True
                    )
                raw = dest.read_bytes()
                if hashlib.sha256(raw).hexdigest() != sig:
                    raise ValueError(file)
            data = json.loads(raw)
            assert issue == data.get("instance_id", issue)
            yield issue, data["messages"]
        proc.stdin.close()
        assert proc.wait() == 0


def parse(messages, flow):
    n = 0
    sub = []
    events = []
    calls = []
    for i, m in enumerate(messages):
        if m["role"] != "assistant":
            continue
        n += 1
        blocks = FENCE.findall(content(m))
        if len(blocks) != 1:
            flow["unparsed"] += 1
            continue
        cmd = blocks[0].strip()
        if SENTINEL.search(cmd):
            sub.append(n)
        mode = classify(cmd)
        if mode not in ("plain", "filter"):
            continue
        sig = digest(cmd)[:20]
        calls.append([n, sig, selectors(cmd)])
        nxt = messages[i + 1] if i + 1 < len(messages) else {}
        text = content(nxt) if nxt.get("role") == "user" else ""
        out = OUTPUT.match(text)
        if (
            not out
            or text.count("<output>") != 1
            or text.count("</output>") != 1
            or "<output_tail>" in text
        ):
            flow["missing_or_clipped"] += 1
            continue
        result = summary(cmd, out[2], mode)
        flow[result] += 1
        if result in ("p", "f"):
            events.append([n, result, sig, mode, int(out[1])])
    flow["turns"] += n
    return n, sub, calls, events


def extract(fetch=False):
    data = {}
    for name in PINS:
        rows = []
        flow = Counter()
        for i, (issue, messages) in enumerate(records(name, fetch)):
            flow["raw"] += 1
            if not i:
                excluded = issue
                continue
            if messages is None:
                flow["oversize"] += 1
                continue
            repo = issue.removeprefix("instance_").rsplit("-", 1)[0]
            if "_pro_traj" in name:
                repo = re.split(r"-[a-f0-9]{40}-", issue.removeprefix("instance_"))[0]
            n, sub, calls, events = parse(messages, flow)
            rows.append(
                [repo, digest(issue)[:20], digest(messages)[:24], n, sub, calls, events]
            )
        data[name] = {"excluded": excluded, "flow": dict(flow), "rows": rows}
    return data


def select(rows, filters=False, repeat=False, zero=False):
    for model, (repo, issue, _, n, sub, calls, events) in rows:
        stop = sub[0] if sub else n + 1
        eligible = [e for e in events if e[0] < stop and (filters or e[3] == "plain")]
        if not eligible:
            continue
        t, s, cmd, _, code = eligible[0]
        if repeat:
            if s != "f":
                continue
            new = next((e for e in eligible[1:] if e[2] == cmd), None)
            if not new:
                continue
            t, s, cmd, _, code = new
        if zero and code:
            continue
        submit = int(stop <= t + 3) if n >= t + 3 or sub else None
        again = any(t < i <= t + 5 and i < stop and sig == cmd for i, sig, _ in calls)
        retry = int(again) if again or n >= t + 5 or sub else None
        yield (
            s,
            (repo, model, (t - 1) // 10, False),
            issue,
            {"submit": submit, "retry": retry},
            None,
            None,
        )


def evaluate(items, metric):
    counts = {}
    ranges = []
    rates = []
    for s in ("p", "f"):
        outcomes = [d[metric] for signal, _, _, d, _, _ in items if signal == s]
        m = outcomes.count(None)
        y = sum(v for v in outcomes if v is not None)
        n = len(outcomes)
        counts[s] = [y, n - m, m]
        if n:
            ranges.append((y / n, (y + m) / n))
        if n > m:
            rates.append(y / (n - m))
    if len(ranges) == 2:
        counts["bounds"] = [ranges[0][0] - ranges[1][1], ranges[0][1] - ranges[1][0]]
    if len(rates) == 2:
        counts["delta"] = rates[0] - rates[1]
    obs = [
        (s, k[0], i, d[metric]) for s, k, i, d, _, _ in items if d[metric] is not None
    ]
    counts["issues"] = len({i for _, _, i, _ in obs})
    counts["repos"] = len({r for _, r, _, _ in obs})
    counts["adjusted"] = balance(items, metric)
    # Each release has one run per issue and model, so match across models here.
    paired = [(s, (r,), i, {metric: y}, None, None) for s, r, i, y in obs]
    counts["issue"] = balance(paired, metric, "issue")
    raw = balance(paired, metric)
    if raw:
        counts["within_repo"] = raw
    drops = []
    for repo in sorted({r for _, r, _, _ in obs}):
        sample = [
            [y for s, r, _, y in obs if r != repo and s == signal]
            for signal in ("p", "f")
        ]
        if all(sample):
            drops.append(mean(sample[0]) - mean(sample[1]))
    if drops:
        counts["omit"] = [min(drops), max(drops)]
    if metric == "submit" and obs:
        for k, forecast in (("test", P), ("constant", {"p": BASE, "f": BASE})):
            counts[k] = {
                "brier": mean((forecast[s] - y) ** 2 for s, _, _, y in obs),
                "errors": sum((forecast[s] >= 0.5) != y for s, _, _, y in obs),
            }
    return counts


def analyze(rows):
    first = list(select(rows))
    return {
        "submit": evaluate(first, "submit"),
        "race5": race(rows),
        "brier_gap": decompose(first, P, BASE),
        "retry": evaluate(first, "retry"),
        "repeat": evaluate(list(select(rows, repeat=True)), "submit"),
        "filters": evaluate(list(select(rows, filters=True)), "submit"),
        "zero": evaluate(list(select(rows, filters=True, zero=True)), "submit"),
    }


def report(data):
    out = {}
    for panel in ("verified", "pro"):
        seen = set()
        pooled = []
        counts = Counter()
        for name in sorted(data):
            if "_" + panel + "_traj" not in name:
                continue
            batch = []
            for r in data[name]["rows"]:
                key = tuple(r[1:3])
                if key in seen:
                    counts["duplicates"] += 1
                    continue
                seen.add(key)
                batch.append((name, r))
            pooled += batch
            out[name] = analyze(batch)
        out[panel] = analyze(pooled)
        out[panel]["unique"] = len(pooled)
        out[panel]["duplicates"] = counts["duplicates"]
    return out

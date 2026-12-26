"""Read public messages as data. Retain turn numbers and test categories only."""

import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from feedback.parser import EXEC, classify, parse_line
from feedback.records import digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "grid/jobs/behavior"
SOURCE = json.loads((HERE / "source.json").read_text())
URL = "https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories/resolve/"
WRITE = {"create", "str_replace", "insert", "undo_edit"}
REVIEW = "Thank you for your work on this issue. Please carefully follow the steps below to help review your changes."
RM = re.compile(r"(?:^|&&|;|\n)\s*rm\s+")
BLOCK = re.compile(
    r"^```(?:bash|sh)?[ \t]*\r?\n(.*?)\r?\n```[ \t]*$", re.MULTILINE | re.DOTALL
)


def source(name, fetch):
    path = ROOT / ("SWE-smith-trajecto-" + name)
    if fetch and not path.exists():
        ROOT.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".part")
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "3",
                "--max-time",
                "1800",
                URL + SOURCE["revision"] + "/data/" + name,
                "-o",
                temp,
            ],
            check=True,
        )
        if hashlib.sha256(temp.read_bytes()).hexdigest() != SOURCE["files"][name]:
            raise ValueError(name)
        temp.replace(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE["files"][name]:
        raise ValueError(name)
    return path


def content(m):
    v = m.get("content")
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return "\n".join(x.get("text", "") for x in v if isinstance(x, dict))
    return ""


def action(m, mode):
    if mode == "tool":
        tools = m.get("tool_calls") or []
        if len(tools) != 1:
            return None
        fn = tools[0]["function"]
        args = fn.get("arguments") or "{}"
        try:
            args = json.loads(args) if isinstance(args, str) else args
        except ValueError:
            return None
        if not isinstance(args, dict):
            return None
        name, cmd = fn["name"], args.get("command", "")
    elif mode == "xml":
        text = content(m)
        parts = re.findall(r"<function=(\w+)>(.*?)</function>", text, re.DOTALL)
        if len(parts) != 1:
            return None
        name, body = parts[0]
        args = re.findall(r"<parameter=command>(.*?)</parameter>", body, re.DOTALL)
        cmd = args[0] if len(args) == 1 else ""
    else:
        blocks = BLOCK.findall(content(m))
        if len(blocks) != 1:
            return None
        cmd = blocks[0].strip()
        if cmd == "submit":
            return "submit", ""
        if cmd.startswith("str_replace_editor "):
            return "str_replace_editor", cmd.split()[1]
        return "bash", cmd
    if name == "submit":
        return name, ""
    if not isinstance(cmd, str) or not cmd.strip():
        return None
    return name, cmd.strip()


def summary(cmd, output, mode="plain"):
    if classify(cmd) != mode:
        return "complex"
    if not output:
        return "missing"
    if any(
        w in output.lower()
        for w in (
            "output truncated",
            "output has been truncated",
            "output was truncated",
            "output too long",
            "<output_tail>",
            "<response clipped",
            "<observation truncated",
            "lines omitted",
            "output exceeded",
        )
    ):
        return "truncated"
    lines = output.strip().splitlines()
    if not lines or not (result := parse_line(lines[-1])):
        return "unrecognized"
    if any(parse_line(l) for l in lines[:-1] if " in " in l):
        return "multiple"
    return result


def parse(messages, mode, flow):
    events = []
    marks = {k: [] for k in ("submit", "review", "write", "remove", "test")}
    t = 0
    for i, m in enumerate(messages):
        if m["role"] != "assistant":
            continue
        t += 1
        a = action(m, mode)
        if a is None:
            flow["unparsed_actions"] += 1
            continue
        name, cmd = a
        follow = messages[i + 1] if i + 1 < len(messages) else {}
        out = (
            content(follow)
            if follow.get("role") == ("tool" if mode == "tool" else "user")
            else ""
        )
        if name == "submit":
            marks["submit"].append(t)
            if REVIEW in out:
                marks["review"].append(t)
        elif name == "str_replace_editor" and cmd in WRITE:
            marks["write"].append(t)
        elif name == "bash":
            if RM.search(cmd):
                marks["remove"].append(t)
            if ("pytest" in cmd or "py.test" in cmd) and EXEC.search(cmd):
                marks["test"].append(t)
                kind = summary(cmd, out)
                flow["tests_" + kind] += 1
                if kind in ("p", "f"):
                    events.append([t, kind, digest(cmd)[:20]])
    flow["turns"] += t
    return [t, *marks.values(), events]


def shard(name, fetch=False):
    from pyarrow.parquet import ParquetFile

    mode = name.split("-")[0]
    rows = []
    flow = Counter()
    for batch in ParquetFile(source(name, fetch)).iter_batches(
        batch_size=24,
        use_threads=False,
        columns=["messages", "instance_id", "model", "resolved", "traj_id"],
    ):
        for data in batch.to_pylist():
            flow["raw"] += 1
            issue = data["instance_id"]
            if issue in SOURCE["exclude"]:
                flow["example"] += 1
                continue
            msg = json.loads(data["messages"])
            if any(m.get("tool_calls") for m in msg):
                encoding = "tool"
            elif any(
                "<function=" in content(m) for m in msg if m["role"] == "assistant"
            ):
                encoding = "xml"
            else:
                encoding = mode
            flow["encoding_" + encoding] += 1
            history = digest(msg)[:24]
            row = parse(msg, encoding, flow)
            rows.append(
                [
                    data["model"],
                    issue.split(".")[0],
                    digest(issue)[:20],
                    history,
                    data["resolved"],
                    *row[:-1],
                    encoding,
                    digest(data["traj_id"])[:20],
                    row[-1],
                ]
            )
    return {"flow": dict(flow), "rows": rows}


def combine(parts):
    out = {}
    for name, part in parts.items():
        mode = name.split("-")[0]
        group = out.setdefault(mode, {"flow": Counter(), "rows": []})
        group["flow"].update(part["flow"])
        group["rows"].extend(part["rows"])
    for group in out.values():
        flow = group["flow"]
        seen = {}
        issues = set()
        ids = set()
        kept = []
        for r in group["rows"]:
            key = tuple(r[2:4])
            if key in seen:
                flow["duplicate"] += 1
                flow["label_conflict"] += int(seen[key] != r[4])
                continue
            seen[key] = r[4]
            issues.add(r[2])
            ids.add(r[-2])
            if r[-1] and (not r[6] or r[-1][0][0] < r[6][0]):
                kept.append(r)
        flow["unique"] = len(seen)
        group.update(rows=kept, issues=sorted(issues), ids=sorted(ids))
    return out

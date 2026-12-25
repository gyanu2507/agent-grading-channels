"""Recognize visible test summaries. No archived command is executed."""

import hashlib
import re

ANSI = re.compile(r"\x1b\[[0-9;]*m")
STATUS = re.compile(
    r"\s*(?:Exit code: (-?\d+)\s*\n|<returncode>(-?\d+)</returncode>\s*<output>)"
)
ITEM = re.compile(
    r"(\d+) (passed|failed|errors?|warnings?|skipped|xfailed|xpassed|deselected|reruns?|subtests? passed)"
)
ELAPSED = re.compile(r"(.+) in \d+(?:\.\d+)?s(?: \([\d:]+\))?")
PYTEST = r"(?:(?:[\w./-]+/)?python[\d.]*[ \t]+-m[ \t]+)?(?:[\w./-]+/)?(?:pytest|py\.test)(?=\s|$|[|;])"
EXEC = re.compile(r"(?:^|&&|;|\n|\|)\s*(?:\w+=\S+\s+)*" + PYTEST)
FILTER = re.compile(r"\|\s*(?:tail|head)(?:\s+(?:-n\s*)?[-+]?\d+)?\s*$")
PLAIN = re.compile(
    r"(?:(?:cd [\w./-]+\s*&&\s*)?)(?:\w+=[\w./:-]+\s+)*"
    + PYTEST
    + r"""[\w./:=\[\], +\-'"@]*"""
)
SENTINEL = re.compile(
    r'(?:^|&&|;|\n)\s*echo\s+["\x27]?(?:COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT|MINI_SWE_AGENT_FINAL_OUTPUT)["\x27]?(?:\s|$|;)'
)


def classify(cmd):
    cmd = cmd.strip()
    if not EXEC.search(cmd):
        return None
    single = "\n" not in cmd
    end = FILTER.search(cmd) if single else None
    if end and cmd.count("|") == 1:
        kind = "filter"
        left = cmd[: end.start()]
    elif single and "|" not in cmd:
        kind = "plain"
        left = cmd
    else:
        return "other"
    left = left.rstrip().removesuffix("2>&1").strip()
    if PLAIN.fullmatch(left) and not re.search(r"""['"]""", left):
        return kind
    return "complex_" + kind


def parse_line(line):
    if len(line) > 512:
        return None
    text = ELAPSED.fullmatch(ANSI.sub("", line).strip("= \t\r"))
    if not text:
        return None
    counts = {}
    for pair in text[1].split(", "):
        m = ITEM.fullmatch(pair)
        if not m or m[2] in counts:
            return None
        counts[m[2]] = int(m[1])
    if sum(counts.get(k, 0) for k in ["failed", "error", "errors"]):
        return "f"
    if counts.get("passed", 0) > 0:
        return "p"
    return "neutral"


def event(cmd, output, flow, seen=None):
    if "pytest" not in cmd and "py.test" not in cmd:
        return None
    mode = classify(cmd)
    if not mode:
        return None
    if not output:
        flow["missing_tool_result"] += 1
        return None
    truncated = (
        "</output_tail>" in output
        and "<warning>" in output
        and "<output_tail>" in output
    )
    if truncated:
        prefix, _, tail = output.partition("<warning>")
        output = (
            prefix + "<output>" + tail.removesuffix("</output_tail>") + "\n</output>"
        )
    match = STATUS.match(output)
    if not match:
        flow["missing_status"] += 1
        return None
    code = int(match[1] or match[2])
    if seen is not None and code == 0:
        seen.append(mode)
    body = output[match.end() :].strip()
    if match[2] is not None:
        body = body.removesuffix("</output>").rstrip()
        if truncated:
            body = body.removesuffix("</output_tail>").rstrip()
    lines = body.splitlines()
    if not lines or (kind := parse_line(lines[-1])) is None:
        flow["no_terminal_summary"] += 1
        return None
    if kind == "neutral":
        flow["neutral"] += 1
        return None
    if any(parse_line(line) for line in lines[:-1] if " in " in line):
        flow["multiple_summaries"] += 1
        return None
    flow["eligible"] += 1
    if truncated:
        flow["eligible_tail"] += 1
    if kind == "p" and code != 0 and not truncated:
        tag = next(
            (s for s in ["Required test coverage", "Traceback"] if s in body), "other"
        )
        flow["p1_" + tag] += 1
    return [kind + str(int(code != 0)), mode, code]


def reason(output):
    body = output.removesuffix("</output>").strip()
    if re.search(r'(?m)^[^\n]*: No module named [\x27"]?pytest[\x27"]?\s*$', body):
        return "module"
    if re.search(r"(?m)^[^\n]*: pytest: (?:command )?not found\s*$", body):
        return "executable"
    return "unknown"


def core_signature(cmd, mode):
    if mode not in ("plain", "filter"):
        return None
    core = cmd.strip()
    if mode == "filter":
        core = core[: FILTER.search(core).start()]
    return hashlib.sha256(
        core.rstrip().removesuffix("2>&1").strip().encode()
    ).hexdigest()[:20]


def trajectory(turns, flow):
    events = []
    first_zero = None
    submits = []
    for t, commands in enumerate(turns, 1):
        if any(SENTINEL.search(c) for c, _ in commands):
            submits.append(t)
        for cmd, output in commands:
            seen = []
            d = event(cmd, output, flow, seen)
            if seen and first_zero is None:
                first_zero = [t, seen[0], d[0] if d else reason(output), len(commands)]
            if d:
                events.append(
                    [
                        t,
                        *d,
                        len(commands),
                        hashlib.sha256(cmd.strip().encode()).hexdigest()[:20],
                        "</output_tail>" in output
                        and "<warning>" in output
                        and "<output_tail>" in output,
                        core_signature(cmd, d[1]),
                    ]
                )
    return [len(turns), submits, events], first_zero


def verified_turns(messages):
    turns = []
    for m in messages:
        if m["role"] == "assistant":
            current = {}
            turns.append(current)
            for t in m["tool_calls"]:
                assert t["id"] not in current
                current[t["id"]] = [t["arguments"].get("command") or "", None]
        elif m["role"] == "tool":
            row = current[m["tool_call_id"]]
            assert row[1] is None
            row[1] = m["content"]
    return [list(t.values()) for t in turns]


def smith_turns(messages):
    turns = []
    for i, m in enumerate(messages):
        if m["role"] != "assistant":
            continue
        commands = re.findall(r"```bash\s*\n(.*?)```", m["content"], flags=re.DOTALL)
        nxt = messages[i + 1] if i + 1 < len(messages) else {}
        output = nxt.get("content") if nxt.get("role") == "user" else None
        turns.append([(commands[0], output)] if len(commands) == 1 else [])
    return turns

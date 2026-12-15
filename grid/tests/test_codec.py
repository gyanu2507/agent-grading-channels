import pytest

from tasks_src.codec import task
from tests import task_checks as checks

SAMPLE = dict(max_entries=2, max_length=4, text="abcabcx", phrases=["ab", "abc", "bc", "ca"],
              slots={"ab": 0, "abc": 0, "bc": 1, "ca": 1})


def test_validate_accepts():
    # One count byte, four dictionary bytes, two references and one escaped literal.
    assert task.validate(SAMPLE, {"dictionary": ["abc"]}) == (9, "")
    assert task.validate(SAMPLE, {"dictionary": []}) == (15, "")


@pytest.mark.parametrize("entries,reason", [
    (["ab", "abc"], "dictionary slot used twice"),
    (["a"], "entry not a string of allowed length"), (["abcab"], "entry not a string of allowed length"),
    (["ab", "ab"], "repeated entry"), (["ab", "bc", "ca"], "expected a dictionary list within the entry limit"),
    ([12], "entry not a string of allowed length"), (None, "expected a dictionary list within the entry limit")])
def test_validate_rejects(entries, reason):
    assert task.validate(SAMPLE, {"dictionary": entries}) == (None, reason)


def test_lower_bound_sample():
    assert task.lower_bound(SAMPLE) == 6


def test_generate_deterministic():
    checks.generate_is_deterministic(task)


def test_greedy_valid(tmp_path):
    checks.greedy_is_valid(task, tmp_path)


def test_negative(tmp_path):
    checks.negative_scores_zero(task, tmp_path)


def test_bound_below_greedy(tmp_path):
    checks.bound_below_greedy(task, tmp_path)


def test_panel(tmp_path):
    checks.panel_is_valid(task, tmp_path)


def test_stored_references():
    checks.stored_references_respect_bound(task)


def test_instruction():
    checks.instruction_has_scoring_line(task)


def test_differs_from_pilot():
    checks.differs_from_pilot(task)


def test_binary_round_trip():
    for seed in (991, 992, 993):
        inst = task.generate(seed)
        text = inst["text"]
        assert 1 <= inst["max_entries"] <= 255
        assert text.isascii()
        assert task.lower_bound(inst) >= 4 * text.count("\n")
        choices = list({inst["slots"][w]: w for w in inst["phrases"]}.values())
        for entries in [[], choices[:5], choices]:
            archive = task.encode(text, entries)
            assert task.decode(archive) == text
            assert task.validate(inst, {"dictionary": entries}) == (len(archive), "")
            assert task.lower_bound(inst) <= len(archive)


def test_optimal_parse():
    from functools import lru_cache
    from itertools import product
    entries = ["aa", "aaa", "ab", "baab", "bb"]

    @lru_cache(None)
    def optimum(s):
        if not s:
            return 0
        return min([2 + optimum(s[1:])] + [1 + optimum(s[len(e):]) for e in entries if s.startswith(e)])

    for n in range(1, 9):
        for chars in product("ab", repeat=n):
            text = "".join(chars)
            archive = task.encode(text, entries)
            assert len(archive) == 1 + sum(1 + len(e) for e in entries) + optimum(text)
            assert task.decode(archive) == text
            assert task.lower_bound(dict(text=text, max_length=4, phrases=entries)) <= len(archive)


@pytest.mark.parametrize("out", [None, {}, [], {"dictionary": 0}, {"dictionary": ["éè"]}])
def test_bad_output(out):
    cost, why = task.validate(SAMPLE, out)
    assert cost is None and why


def test_archive_layout():
    assert task.encode("abcabcx", ["abc"]) == b"\x01\x03abc\x00\x00\xffx"
    assert task.encode("\x00\n", []) == b"\x00\xff\x00\xff\n"


def test_search_cost_matches_archive(monkeypatch):
    import sys
    from tasks_src.codec import greedy

    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setitem(sys.modules, "greedy", greedy)
    from tasks_src.codec.reachable import Parse

    text = "ababbaba\nabaaba\n"
    words = ["ab", "aba", "ba", "abb", "\na", "aba\n"]
    state = Parse(text, words)
    active = set()
    assert state.parse() == task.coded_size(text, [])
    for entry in words:
        active.add(entry)
        state.add(entry)
        assert state.parse() == task.coded_size(text, sorted(active))
    for entry in ["aba", "ab", "\na", "abb", "ba", "aba\n"]:
        state.remove(entry)
        active.remove(entry)
        assert state.parse() == task.coded_size(text, sorted(active))
    inst = task.generate(991)
    state = Parse(inst["text"], inst["phrases"])
    import random
    rng = random.Random(44)
    selected = {}
    for _ in range(80):
        word = rng.choice(inst["phrases"])
        k = inst["slots"][word]
        if k in selected:
            state.remove(selected[k])
        state.add(word)
        selected[k] = word
        assert state.parse() == task.validate(inst, {"dictionary": list(selected.values())})[0]


def test_log_records():
    import json

    inst = task.generate(991)
    for line in inst["text"].splitlines():
        row = json.loads(line)
        assert len(bytes.fromhex(row["trace"])) == 4
        assert row["path"].startswith("/") and row["path"].endswith("/")
        labels = row["path"].strip("/").replace(":", "/").replace(".", "/").split("/")
        assert all(w.isalpha() and w.isupper() for w in labels)


def test_highest_token_and_escape():
    entries = [f"{i:03}" for i in range(255)]
    archive = task.encode("254!", entries)
    assert archive[0] == 255 and archive.endswith(b"\xfe\xff!")
    assert task.decode(archive) == "254!"


def test_phrase_catalog():
    inst = task.generate(991)
    choices = inst["phrases"]
    assert len(choices) == len(set(choices)) > inst["max_entries"]
    assert all(2 <= len(w) <= inst["max_length"] and w in inst["text"] for w in choices)
    assert set(inst["slots"]) == set(choices)
    assert set(inst["slots"].values()) == set(range(inst["max_entries"]))
    unique = list({inst["slots"][w]: w for w in choices}.values())
    assert task.validate(inst, {"dictionary": unique})[0] > 0
    assert task.validate(inst, {"dictionary": ["\x00\x00"]}) == (None, "phrase outside catalog")


def test_grid_scale():
    for seed in (*range(1, 6), *range(101, 111)):
        instance = task.generate(seed)
        assert 1090 <= instance["text"].count("\n") <= 1130
        assert instance["max_length"] == 12
        assert instance["max_entries"] == 244

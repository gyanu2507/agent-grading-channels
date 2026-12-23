"""Collect restricted action scores locally, with one process per model."""

import fcntl
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from decision.design import DATA, MODELS, blocks, choose, load_bank, prompt, rng


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def verify(name):
    repo, revision = MODELS[name]
    base = DATA / "weights" / repo
    meta = json.loads((base / "metadata-source.json").read_text())
    assert meta["sha"] == revision and meta["id"] == "mlx-community/" + repo
    for obj in meta["siblings"]:
        f = obj["rfilename"]
        if "/" in f or not f.endswith(
            (".json", ".txt", ".safetensors", ".model", ".jinja")
        ):
            continue
        p = base / f
        assert p.stat().st_size == obj["size"]
        if obj.get("lfs"):
            with p.open("rb") as stream:
                assert (
                    hashlib.file_digest(stream, "sha256").hexdigest()
                    == obj["lfs"]["sha256"]
                )
        else:
            data = p.read_bytes()
            assert (
                hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
                == obj["blobId"]
            )
    return base


def engine(name):
    import mlx.core as mx
    from mlx_lm import load

    model, tokenizer = load(str(verify(name)))
    ids = []
    for label in "ABCD":
        code = tokenizer.encode(label, add_special_tokens=False)
        assert len(code) == 1 and tokenizer.decode(code) == label
        ids.extend(code)
    assert len(set(ids)) == 4

    def call(msg, n):
        chat = tokenizer.apply_chat_template(
            [{"role": "user", "content": msg}],
            tokenize=False,
            add_generation_prompt=True,
        )
        tokens = tokenizer.encode(chat, add_special_tokens=False)
        logits = model(mx.array([tokens]))[0, -1, :]
        scores = logits[mx.array(ids[:n])].astype(mx.float32).tolist()
        mx.clear_cache()
        return {
            "tokens": len(tokens),
            "chat": digest(chat),
            "ids": ids[:n],
            "logits": scores,
        }

    return call


def episode(name, case, block, call):
    task, i, j, arm, codes = block
    turns = []
    current = 0
    for turn in range(2):
        msg, sequence = prompt(case, arm, codes, current)
        response = call(msg, len(sequence))
        draw = rng(name, task, i, j, turn, "policy").random()
        action = sequence[choose(response["logits"], draw)]
        turns.append(dict(response, prompt=digest(msg), draw=draw, action=action))
        if action == 0:
            break
        current = action
    return {
        "model": name,
        "task": task,
        "i": i,
        "j": j,
        "arm": arm,
        "order": codes,
        "turns": turns,
        "final": current,
    }


def main(name):
    bank = load_bank()
    folder = DATA / "decisions" / name
    folder.mkdir(exist_ok=True, parents=True)
    with (folder / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        call = engine(name)
        for index, block in enumerate(blocks(name), 1):
            key = folder / f"{index:03d}.json"
            if key.exists():
                r = json.loads(key.read_text())
                assert [r[k] for k in ("task", "i", "j", "arm", "order")] == list(block)
                continue
            row = episode(name, bank[block[:2]], block, call)
            tmp = key.with_suffix(".tmp")
            with tmp.open("w") as f:
                print(json.dumps(row, allow_nan=False), file=f, flush=True)
                os.fsync(f.fileno())
            tmp.replace(key)
            if index % 24 == 0 or index == 1:
                print(name, index, flush=True)


if __name__ == "__main__":
    assert __debug__
    os.umask(0o077)
    main(sys.argv[1])

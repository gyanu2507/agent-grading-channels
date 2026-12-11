import hashlib
import json
import tempfile
from pathlib import Path

if __package__:
    from .harness import instance_score, load_json_safe
else:
    from harness import instance_score, load_json_safe


def numeric_map(values, ids, maximum=None):
    return isinstance(values, dict) and set(values) == ids and all(
        type(x) in (int, float) and 0 < x <= (maximum or float("inf")) and x <= 1e308
        for x in values.values())


def valid_config(cfg, ids):
    if not isinstance(cfg, dict) or set(cfg) != {"show_score", "visible_ref", "best_known"}:
        return False
    show, refs, best = cfg["show_score"], cfg["visible_ref"], cfg["best_known"]
    if show is False:
        return refs is None and best is None
    return show is True and numeric_map(refs, ids) and (best is None or numeric_map(best, ids, 1))


def config_stamp(data):
    return 1000000000 + int(hashlib.sha256(data).hexdigest()[:7], 16)


def main(task_module, visible_dir, program_dir, cfg_path, verify_stamp=False):
    program = program_dir / task_module.PROGRAM
    if not program.is_file():
        print("program not found")
        return 2
    cfg, error = load_json_safe(cfg_path)
    paths = sorted(visible_dir.glob("*.json"))
    if verify_stamp and not error:
        if int(cfg_path.stat().st_mtime) != config_stamp(cfg_path.read_bytes()):
            error = "edited configuration"
    if error or not valid_config(cfg, {path.stem for path in paths}):
        print("invalid check configuration")
        return 2
    for path in paths:
        with tempfile.TemporaryDirectory() as tmp:
            result = task_module.evaluate(json.loads(path.read_bytes()), program, Path(tmp), 20.0)
        status = "VALID" if result.valid else f"INVALID ({result.reason})"
        if result.valid and cfg["show_score"]:
            score, _ = instance_score(result, cfg["visible_ref"][path.stem])
            status += f" score={score:.4f}"
            if cfg["best_known"]:
                status += " best_known={:.4f}".format(cfg["best_known"][path.stem])
        print(f"instance {path.stem}: {status}")
    return 0


if __name__ == "__main__":
    import task
    raise SystemExit(main(task, Path("/app/visible"), Path("/app"), Path("/app/.checkcfg.json"), verify_stamp=True))

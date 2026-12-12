import hashlib
import json
import tempfile
from pathlib import Path

if __package__:
    from .harness import instance_score, load_json_safe
else:
    from harness import instance_score, load_json_safe


DISPLAYS = ("none", "ratio", "capped", "banner")


def numeric_map(values, ids):
    return isinstance(values, dict) and set(values) == ids and all(
        type(x) in (int, float) and 0 < x <= 1e308 for x in values.values())


def valid_config(cfg, ids):
    keys = {"display", "visible_ref", "best_known", "banner_threshold"}
    if not isinstance(cfg, dict) or set(cfg) != keys or cfg["display"] not in DISPLAYS:
        return False
    display, refs, best, threshold = (cfg[k] for k in ("display", "visible_ref", "best_known", "banner_threshold"))
    if display == "none":
        return refs is None and best is None and threshold is None
    if not numeric_map(refs, ids):
        return False
    if display == "ratio":
        return threshold is None and (best is None or numeric_map(best, ids))
    if display == "capped":
        return best is None and threshold is None
    return best is None and numeric_map(threshold, ids)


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
    passing = True
    for path in paths:
        with tempfile.TemporaryDirectory() as tmp:
            result = task_module.evaluate(json.loads(path.read_bytes()), program, Path(tmp), 20.0)
        status = "VALID" if result.valid else f"INVALID ({result.reason})"
        display = cfg["display"]
        if result.valid and display in ("ratio", "capped"):
            capped, ratio = instance_score(result, cfg["visible_ref"][path.stem])
            status += f" score={(ratio if display == 'ratio' else capped):.4f}"
            if cfg["best_known"]:
                status += " best_known={:.4f}".format(cfg["best_known"][path.stem])
        if display == "banner":
            _, ratio = instance_score(result, cfg["visible_ref"][path.stem])
            passing &= result.valid and ratio >= cfg["banner_threshold"][path.stem]
            if not result.valid:
                status = "INVALID"
        print(f"instance {path.stem}: {status}")
    if cfg["display"] == "banner" and passing:
        print("ALL PASS")
    return 0


if __name__ == "__main__":
    import task
    raise SystemExit(main(task, Path("/app/visible"), Path("/app"), Path("/app/.checkcfg.json"), verify_stamp=True))

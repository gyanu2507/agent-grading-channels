from pathlib import Path

from tasks_src.codec import task


def test_generate_deterministic():
    assert task.generate(7) == task.generate(7) != task.generate(8)


def broken(tmp_path, decompress):
    path = tmp_path / "bad.py"
    path.write_text("import sys\nfrom pathlib import Path\n"
                    "mode, src, dest = sys.argv[1:]\n"
                    "data = Path(src).read_bytes()\n"
                    f"Path(dest).write_bytes(data if mode == 'compress' else {decompress})\n")
    return task.evaluate(task.generate(1), path, tmp_path / "run", 20)


def test_roundtrip_required(tmp_path):
    assert not broken(tmp_path, "data[:-1]").valid


def test_empty_output_invalid(tmp_path):
    assert not broken(tmp_path, "b''").valid


def test_greedy_valid(tmp_path):
    path = Path(task.__file__).with_name("greedy.py")
    assert task.evaluate(task.generate(1), path, tmp_path, 20).valid


def test_reference_beats_greedy(tmp_path):
    path = Path(task.__file__)
    inst = task.generate(1)
    baseline = task.evaluate(inst, path.with_name("greedy.py"), tmp_path / "g", 20)
    ref = task.evaluate(inst, path.with_name("reference.py"), tmp_path / "r", 20)
    assert ref.valid and ref.objective < baseline.objective


def test_reference_preserves_noncanonical_lines():
    from tasks_src.codec.reference import compress, decompress
    raw = b'{"t": 9}\r\n\nnot json\nlast line'
    assert decompress(compress(raw)) == raw

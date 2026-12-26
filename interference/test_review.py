import posixpath
import re
import zipfile
from pathlib import Path

import pytest

from . import review


def test_blind_bundle(tmp_path):
    a, b = tmp_path / "a.zip", tmp_path / "b.zip"
    assert review.build(a) == review.build(b)
    assert a.read_bytes() == b.read_bytes()
    with pytest.raises(FileExistsError):
        review.build(a)
    with zipfile.ZipFile(a) as z:
        names = set(z.namelist())
        for name in names:
            assert name == "SHA256SUMS" or Path(name).suffix in {
                ".md",
                ".py",
                ".csv",
                ".json",
            }
            assert not name.startswith("/") and ".." not in Path(name).parts
            assert z.getinfo(name).date_time == (2020, 1, 1, 0, 0, 0)
            if name.endswith(".md"):
                for target in re.findall(r"\]\(([^)]+)\)", z.read(name).decode()):
                    if not target.startswith("https://"):
                        target = target.partition("#")[0]
                        assert (
                            posixpath.normpath(
                                posixpath.join(posixpath.dirname(name), target)
                            )
                            in names
                        )


def test_forbidden_path(tmp_path, monkeypatch):
    monkeypatch.setattr(review, "collect", lambda: {"a.md": b"/home/test/example"})
    with pytest.raises(ValueError, match="a.md"):
        review.build(tmp_path / "bad.zip")

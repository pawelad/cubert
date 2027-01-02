"""Check that e2e:projects commits only in its clones."""

from __future__ import annotations

import os
import shutil
import subprocess
from typing import TYPE_CHECKING

from tests.support import ROOT, commit_all, run

if TYPE_CHECKING:
    from pathlib import Path


def test_failed_clone_leaves_the_checkout_alone(tmp_path: Path) -> None:
    root = tmp_path / "cubert"
    (root / "scripts").mkdir(parents=True)
    for name in ("e2e_env.sh", "render_fixtures.sh"):
        shutil.copy(ROOT / "scripts" / name, root / "scripts")
    mise_config = "template/.config/mise/config.toml"
    (root / mise_config).parent.mkdir(parents=True)
    shutil.copy(ROOT / mise_config, root / mise_config)
    (root / ".copier-answers.yml").write_text("_src_path: original\n")
    run(["git", "init", "--quiet"], root)
    head = commit_all(root, "chore: base")
    (root / ".copier-answers.yml").write_text("_src_path: uncommitted\n")
    not_a_repository = tmp_path / "project"
    not_a_repository.mkdir()

    result = subprocess.run(  # noqa: S603
        ["bash", str(ROOT / "mise-tasks/e2e/projects")],  # noqa: S607
        cwd=root,
        env={
            **os.environ,
            "usage_path": f"'{not_a_repository}'",
            "usage_out": str(tmp_path / "out"),
        },
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert "git clone failed" in result.stderr
    assert run(["git", "rev-parse", "HEAD"], root).strip() == head
    assert (root / ".copier-answers.yml").read_text() == "_src_path: uncommitted\n"

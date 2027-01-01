"""Check copier.yml's questions, which an interactive copy asks from top to bottom."""

from __future__ import annotations

import re

from tests.support import ROOT


def test_no_question_depends_on_a_later_one() -> None:
    # A later answer is undefined, so Copier would skip the question without a word.
    text = (ROOT / "copier.yml").read_text()
    blocks = re.findall(r"^([a-z]\w*):\n((?:(?:[ ].*)?\n)+)", text, re.MULTILINE)
    names = [name for name, _ in blocks]
    assert {"ansible", "secrets_provider", "changelog"} <= set(names)

    late = []
    for index, (name, body) in enumerate(blocks):
        code = " ".join(re.findall(r"\[\[.*?\]\]|\[%.*?%\]", body, re.DOTALL))
        words = set(re.findall(r"\w+", re.sub(r"'[^']*'", "", code)))
        late += [
            f"{name} reads {other}" for other in names[index + 1 :] if other in words
        ]
    assert late == []

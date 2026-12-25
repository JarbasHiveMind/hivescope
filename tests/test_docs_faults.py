"""The examples of docs/faults.md run as they are written."""
import re
from pathlib import Path

import pytest

PAGE = Path(__file__).parent.parent / "docs" / "faults.md"
EXAMPLES = re.findall(r"```python\n(.*?)```", PAGE.read_text(encoding="utf-8"), re.S)


def test_the_page_has_its_examples():
    assert len(EXAMPLES) == 7


@pytest.mark.parametrize("example", EXAMPLES,
                         ids=[f"example {n}" for n in range(1, len(EXAMPLES) + 1)])
def test_example(example):
    exec(compile(example, str(PAGE), "exec"), {})

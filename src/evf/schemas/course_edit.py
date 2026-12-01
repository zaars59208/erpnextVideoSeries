"""Edit a lesson's status in course.yaml without reformatting the file.

The catalogue is hand-maintained (comments, flow mappings), so it is edited as
text: only the `status:` line of one lesson block changes, then the whole file
is re-validated.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from evf.schemas.course import Course, LessonStatus


def set_lesson_status(path: Path, lesson_id: str, status: LessonStatus) -> None:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    start = next(
        (i for i, ln in enumerate(lines) if re.match(rf"^\s*-\s+lesson_id:\s*{lesson_id}\s*$", ln)),
        None,
    )
    if start is None:
        raise KeyError(f"{lesson_id} not found in {path}")
    dash_indent = len(lines[start]) - len(lines[start].lstrip())
    field_indent = " " * (dash_indent + 2)
    end = start + 1
    while end < len(lines):
        ln = lines[end]
        if ln.strip() and len(ln) - len(ln.lstrip()) <= dash_indent:
            break
        end += 1
    new_line = f"{field_indent}status: {status.value}\n"
    for i in range(start + 1, end):
        if re.match(rf"^{field_indent}status:", lines[i]):
            lines[i] = new_line
            break
    else:
        insert_at = end
        while insert_at > start + 1 and not lines[insert_at - 1].strip():
            insert_at -= 1
        lines.insert(insert_at, new_line)
    text = "".join(lines)
    Course.model_validate(yaml.safe_load(text))  # never write an invalid catalogue
    path.write_text(text, encoding="utf-8", newline="\n")

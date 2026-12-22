"""Fail a pull request that touches storage code without a filled-in Spanner cost section.

Reads the pull request body from the ``PR_BODY`` environment variable and the
changed paths from ``git diff --name-only <base>...HEAD``. Rules and wording:
``docs/runbooks/spanner-cost-review.md``.

    PR_BODY="$(gh pr view --json body --jq .body)" \
        python scripts/check_spanner_cost_section.py origin/integration/engram-ontology-v2
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

SECTION_HEADING = "## Spanner cost"
# Code whose changes can add or alter a storage read or write
STORAGE_PATHS = (
    "src/context_graph/adapters/",
    "src/context_graph/ports/",
    "src/context_graph/retrieval/",
    "src/context_graph/worker/",
    "src/context_graph/migration/",
    "src/context_graph/ontology/rebuild.py",
)
# The LLM client adapter holds no storage code
EXEMPT_PATHS = ("src/context_graph/adapters/llm/",)
MINIMUM_ANSWER_CHARS = 12


def storage_paths_changed(changed_paths: list[str]) -> list[str]:
    """The changed paths that count as storage code."""
    return [
        path
        for path in changed_paths
        if path.startswith(STORAGE_PATHS) and not path.startswith(EXEMPT_PATHS)
    ]


def cost_section_text(body: str) -> str | None:
    """The author's text under the Spanner cost heading, or None without the heading.

    HTML comments (the template's instructions) are removed, so an untouched
    template yields an empty string.
    """
    lines = body.replace("\r\n", "\n").split("\n")
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.strip().lower() == SECTION_HEADING.lower()
        ),
        None,
    )
    if start is None:
        return None
    section_lines: list[str] = []
    for line in lines[start + 1 :]:
        if re.match(r"^#{1,2} \S", line):
            break
        section_lines.append(line)
    without_comments = re.sub(r"<!--.*?-->", "", "\n".join(section_lines), flags=re.DOTALL)
    return without_comments.strip()


def problem(body: str, changed_paths: list[str]) -> str | None:
    """Why the pull request fails the check, or None when it passes."""
    touched = storage_paths_changed(changed_paths)
    if not touched:
        return None
    section = cost_section_text(body)
    shown = ", ".join(touched[:5]) + (" ..." if len(touched) > 5 else "")
    if section is None:
        return (
            f"This change touches storage code ({shown}) and the description has no "
            f'"{SECTION_HEADING}" section. See docs/runbooks/spanner-cost-review.md.'
        )
    if len(section) < MINIMUM_ANSWER_CHARS:
        return (
            f"This change touches storage code ({shown}) and its "
            f'"{SECTION_HEADING}" section is empty or still the template. '
            'Answer the points, or write "None: <reason>". '
            "See docs/runbooks/spanner-cost-review.md."
        )
    return None


def main(arguments: list[str]) -> int:
    if len(arguments) != 1:
        print("usage: check_spanner_cost_section.py <base-ref>", file=sys.stderr)
        return 2
    changed_paths = subprocess.run(
        ["git", "diff", "--name-only", f"{arguments[0]}...HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    failure = problem(os.environ.get("PR_BODY", ""), changed_paths)
    if failure is not None:
        print(failure, file=sys.stderr)
        return 1
    print("Spanner cost section: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

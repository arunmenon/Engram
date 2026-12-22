"""The pull request check behind docs/runbooks/spanner-cost-review.md."""

from __future__ import annotations

from pathlib import Path

from check_spanner_cost_section import cost_section_text, problem, storage_paths_changed

REPOSITORY = Path(__file__).resolve().parents[2]
STORAGE_CHANGE = ["src/context_graph/adapters/spanner/graph.py", "README.md"]


def test_only_storage_code_counts():
    changed = [
        "src/context_graph/adapters/graph_ops.py",
        "src/context_graph/adapters/llm/client.py",
        "src/context_graph/ontology/rebuild.py",
        "src/context_graph/domain/scoring.py",
        "docs/runbooks/spanner-cost-review.md",
    ]
    assert storage_paths_changed(changed) == [
        "src/context_graph/adapters/graph_ops.py",
        "src/context_graph/ontology/rebuild.py",
    ]


def test_change_outside_storage_passes_without_a_section():
    assert problem("", ["docs/a.md", "src/context_graph/domain/scoring.py"]) is None


def test_storage_change_without_the_section_fails():
    failure = problem("## What this changes\n\nA read.", STORAGE_CHANGE)
    assert failure is not None and "has no" in failure


def test_untouched_template_fails():
    template = (REPOSITORY / ".github" / "pull_request_template.md").read_text()
    assert cost_section_text(template) == ""
    failure = problem(template, STORAGE_CHANGE)
    assert failure is not None and "still the template" in failure


def test_answered_section_passes():
    body = (
        "## What this changes\n\nA lookup.\n\n## Spanner cost\n\n"
        "- Reads: get_nodes, GraphNodes, primary key, constant\n- Not measured\n\n"
        "## Checks\n\npytest"
    )
    assert cost_section_text(body) == (
        "- Reads: get_nodes, GraphNodes, primary key, constant\n- Not measured"
    )
    assert problem(body, STORAGE_CHANGE) is None


def test_none_with_a_reason_passes_and_a_bare_none_fails():
    assert problem("## Spanner cost\n\nNone: renames a log field.", STORAGE_CHANGE) is None
    assert problem("## Spanner cost\r\n\r\nNone\r\n", STORAGE_CHANGE) is not None


def test_subheadings_stay_inside_the_section():
    body = "## Spanner cost\n\n### Reads\n\nOne primary key read per event.\n\n## Checks\n\nx"
    assert cost_section_text(body) == "### Reads\n\nOne primary key read per event."

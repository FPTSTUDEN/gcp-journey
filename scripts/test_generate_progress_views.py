"""Focused tests for lab progress view parsing and rendering."""

from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree

from generate_progress_views import (
    LabRecord,
    RecordError,
    build_capability_map,
    build_capability_matrix,
    build_learning_timeline,
    build_tag_analytics,
    load_record,
    parse_frontmatter,
)


class FrontmatterTests(unittest.TestCase):
    def test_parses_nested_tags_ranks_and_optional_values(self) -> None:
        content = """---
id: sample
title: "A: sample # record"
completed_on: ""
tags:
  topic:
    - observability
  context: []
evidence_ranks:
  topic:
    observability: integrated
---
"""
        metadata = parse_frontmatter(content)
        self.assertEqual(metadata["title"], "A: sample # record")
        self.assertEqual(metadata["tags"]["topic"], ["observability"])
        self.assertEqual(metadata["tags"]["context"], [])
        self.assertEqual(metadata["evidence_ranks"]["topic"]["observability"], "integrated")

    def test_rejects_rank_for_missing_tag(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "lab.md"
            path.write_text(
                "---\nid: sample\ntags:\n  topic: []\nevidence_ranks:\n  topic:\n    iam: applied\n---\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(RecordError, "rank provided for untagged"):
                load_record(path)


def sample_record(
    status: str = "reviewed",
    progress: str = "completed",
    rank: str | None = "applied",
    record_type: str = "lab",
) -> LabRecord:
    ranks = {"topic": {"containers": rank} if rank else {}, "skill": {}, "service": {}, "context": {}}
    return LabRecord(
        path=Path("labs/sample/lab.md"),
        folder="sample",
        title="Sample lab",
        record_id="sample",
        completed_on="2026-01-02",
        record_status=status,
        progress_status=progress,
        record_type=record_type,
        tags={
            "topic": ("containers",),
            "skill": ("deployment",),
            "service": ("gke",),
            "context": ("cluster-management",),
        },
        evidence_ranks=ranks,
        milestones=(),
    )


class ViewTests(unittest.TestCase):
    def test_matrix_links_support_and_distinguishes_draft_rank(self) -> None:
        result = build_capability_matrix([sample_record(status="draft")])
        self.assertIn("Suggested applied", result)
        self.assertIn("../labs/sample/lab.md", result)

    def test_analytics_counts_tagged_records_and_unranked_occurrences(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            taxonomy = Path(temporary) / "TAXONOMY.md"
            taxonomy.write_text(
                "## `topic` — What?\nExamples: `containers`, `iam`.\n",
                encoding="utf-8",
            )
            result = build_tag_analytics([sample_record(rank=None)], taxonomy)
            self.assertIn("| `containers` | 1 |", result)
            self.assertIn("| Not ranked | 4 |", result)
            self.assertIn("`iam`", result)

    def test_map_has_deterministic_rank_and_supporting_links(self) -> None:
        markdown, svg = build_capability_map([sample_record()])
        self.assertIn("Nodes and supporting records", markdown)
        self.assertIn("../labs/sample/lab.md", markdown)
        self.assertIn('fill="#fbbf24"', svg)
        self.assertIn("cluster-management", svg)
        ElementTree.fromstring(svg)

    def test_timeline_highlights_checkpoints_and_projects(self) -> None:
        checkpoint = replace(
            sample_record(progress="majority-completed", rank=None),
            completed_on=None,
        )
        project = replace(
            sample_record(record_type="project", progress="in-progress", rank=None),
            completed_on=None,
        )
        result = build_learning_timeline([checkpoint, project])
        self.assertIn("Independent project", result)
        self.assertIn("Progress checkpoint: majority completed", result)
        self.assertIn("Date not recorded", result)


if __name__ == "__main__":
    unittest.main()

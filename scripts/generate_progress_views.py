"""Generate deterministic progress views from Markdown lab records."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
LABS_DIR = ROOT / "labs"
CATALOG_DIR = ROOT / "catalog"
TAG_GROUPS = ("topic", "skill", "service", "context")
RANKS = ("exposure", "applied", "integrated")
RANK_LABELS = {
    "exposure": "Exposure",
    "applied": "Applied",
    "integrated": "Integrated",
}
RANK_COLORS = {
    "exposure": "#93c5fd",
    "applied": "#fbbf24",
    "integrated": "#34d399",
    None: "#cbd5e1",
}
SEVERITY_ORDER = {rank: index for index, rank in enumerate(RANKS)}


class RecordError(ValueError):
    """A lab record has invalid or unsupported frontmatter."""


@dataclass(frozen=True)
class LabRecord:
    path: Path
    folder: str
    title: str
    record_id: str
    completed_on: str | None
    record_status: str
    progress_status: str
    record_type: str
    tags: dict[str, tuple[str, ...]]
    evidence_ranks: dict[str, dict[str, str]]
    milestones: tuple[str, ...]

    @property
    def link(self) -> str:
        return f"../labs/{self.folder}/lab.md"

    @property
    def status_label(self) -> str:
        return self.record_status if self.record_status else "status not recorded"


def _strip_comment(value: str) -> str:
    quote: str | None = None
    escaped = False
    for index, char in enumerate(value):
        if escaped:
            escaped = False
        elif char == "\\" and quote == '"':
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char in ("'", '"'):
            quote = char
        elif char == "#" and (index == 0 or value[index - 1].isspace()):
            return value[:index].rstrip()
    return value.strip()


def _scalar(value: str, path: Path, line_number: int) -> Any:
    value = _strip_comment(value)
    if not value:
        return ""
    if value in ("[]", "{}"):
        return [] if value == "[]" else {}
    if value.startswith('"'):
        try:
            return json.loads(value)
        except json.JSONDecodeError as error:
            raise RecordError(f"{path}:{line_number}: invalid quoted value: {error}") from error
    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            raise RecordError(f"{path}:{line_number}: unterminated quoted value")
        return value[1:-1].replace("''", "'")
    if value.lower() in ("true", "false"):
        return value.lower() == "true"
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def parse_frontmatter(text: str, path: Path = Path("<record>")) -> dict[str, Any]:
    """Parse the simple nested mappings and lists used by the record schema."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise RecordError(f"{path}: missing opening YAML frontmatter delimiter")
    try:
        end = next(index for index in range(1, len(lines)) if lines[index].strip() == "---")
    except StopIteration as error:
        raise RecordError(f"{path}: missing closing YAML frontmatter delimiter") from error

    entries: list[tuple[int, str, int]] = []
    for index, raw in enumerate(lines[1:end], start=2):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise RecordError(f"{path}:{index}: tabs are not supported for YAML indentation")
        entries.append((len(raw) - len(raw.lstrip()), raw.strip(), index))

    def parse_block(position: int, indent: int) -> tuple[Any, int]:
        if position >= len(entries) or entries[position][0] < indent:
            return {}, position
        is_list = entries[position][1].startswith("- ")
        result: Any = [] if is_list else {}
        while position < len(entries):
            current_indent, content, line_number = entries[position]
            if current_indent < indent:
                break
            if current_indent > indent:
                raise RecordError(f"{path}:{line_number}: unexpected indentation")
            if is_list:
                if not content.startswith("- "):
                    raise RecordError(f"{path}:{line_number}: mixed list and mapping values")
                result.append(_scalar(content[2:].strip(), path, line_number))
                position += 1
                continue
            if content.startswith("- ") or ":" not in content:
                raise RecordError(f"{path}:{line_number}: expected a YAML mapping entry")
            key, raw_value = content.split(":", 1)
            key = key.strip()
            if not key or key in result:
                raise RecordError(f"{path}:{line_number}: empty or duplicate mapping key {key!r}")
            raw_value = raw_value.strip()
            position += 1
            if raw_value:
                result[key] = _scalar(raw_value, path, line_number)
            elif position < len(entries) and entries[position][0] > indent:
                child_indent = entries[position][0]
                result[key], position = parse_block(position, child_indent)
            else:
                result[key] = {}
        return result, position

    if not entries:
        return {}
    metadata, position = parse_block(0, entries[0][0])
    if position != len(entries) or not isinstance(metadata, dict):
        raise RecordError(f"{path}: frontmatter must be a top-level mapping")
    return metadata


def _string(value: Any, field: str, path: Path, default: str = "") -> str:
    if value is None or value == "":
        return default
    if not isinstance(value, str):
        raise RecordError(f"{path}: {field} must be a string")
    return value.strip()


def _string_list(value: Any, field: str, path: Path) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise RecordError(f"{path}: {field} must be a list of strings")
    return tuple(dict.fromkeys(item.strip() for item in value if item.strip()))


def load_record(path: Path) -> LabRecord:
    metadata = parse_frontmatter(path.read_text(encoding="utf-8"), path)
    raw_tags = metadata.get("tags", {})
    if raw_tags is None:
        raw_tags = {}
    if not isinstance(raw_tags, dict):
        raise RecordError(f"{path}: tags must be a mapping")
    tags: dict[str, tuple[str, ...]] = {}
    for group in TAG_GROUPS:
        tags[group] = _string_list(raw_tags.get(group, []), f"tags.{group}", path)

    raw_ranks = metadata.get("evidence_ranks", {})
    if raw_ranks is None:
        raw_ranks = {}
    if not isinstance(raw_ranks, dict):
        raise RecordError(f"{path}: evidence_ranks must be a mapping")
    evidence_ranks: dict[str, dict[str, str]] = {}
    for group in TAG_GROUPS:
        group_ranks = raw_ranks.get(group, {})
        if group_ranks is None:
            group_ranks = {}
        if not isinstance(group_ranks, dict):
            raise RecordError(f"{path}: evidence_ranks.{group} must be a mapping")
        evidence_ranks[group] = {}
        for tag, rank in group_ranks.items():
            if tag not in tags[group]:
                raise RecordError(f"{path}: rank provided for untagged {group} {tag!r}")
            if rank not in RANKS:
                raise RecordError(
                    f"{path}: evidence_ranks.{group}.{tag} must be one of {', '.join(RANKS)}"
                )
            evidence_ranks[group][tag] = rank

    completed_on = _string(metadata.get("completed_on"), "completed_on", path, default="")
    if completed_on:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", completed_on):
            raise RecordError(f"{path}: completed_on must use YYYY-MM-DD format")
        try:
            date.fromisoformat(completed_on)
        except ValueError as error:
            raise RecordError(f"{path}: completed_on must use YYYY-MM-DD format") from error

    record_type = _string(metadata.get("record_type"), "record_type", path, default="lab")
    if record_type not in ("lab", "project"):
        raise RecordError(f"{path}: record_type must be 'lab' or 'project'")
    milestones = _string_list(metadata.get("milestones", []), "milestones", path)
    return LabRecord(
        path=path,
        folder=path.parent.name,
        title=_string(metadata.get("title"), "title", path, default=path.parent.name),
        record_id=_string(metadata.get("id"), "id", path, default=path.parent.name),
        completed_on=completed_on or None,
        record_status=_string(metadata.get("record_status"), "record_status", path),
        progress_status=_string(metadata.get("progress_status"), "progress_status", path),
        record_type=record_type,
        tags=tags,
        evidence_ranks=evidence_ranks,
        milestones=milestones,
    )


def load_records(labs_dir: Path = LABS_DIR) -> list[LabRecord]:
    paths = sorted(path for path in labs_dir.glob("*/lab.md") if path.is_file())
    records = [load_record(path) for path in paths]
    ids: set[str] = set()
    for record in records:
        if record.record_id in ids:
            raise RecordError(f"Duplicate lab record id: {record.record_id}")
        ids.add(record.record_id)
    return records


def taxonomy_examples(path: Path) -> dict[str, set[str]]:
    examples: dict[str, set[str]] = {group: set() for group in TAG_GROUPS}
    current: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        heading = re.fullmatch(r"## `(topic|skill|service|context)`.*", line)
        if heading:
            current = heading.group(1)
            continue
        if line.startswith("## "):
            current = None
        if current:
            examples[current].update(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)*)`", line))
    return examples


def record_link(record: LabRecord) -> str:
    return f"[{record.title}]({record.link})"


def _evidence_phrase(rank: str | None, status: str) -> str:
    if rank is None:
        return "Not ranked"
    label = RANK_LABELS[rank]
    return f"Suggested {label.lower()}" if status == "draft" else label


def _rank_is_draft(
    records: list[LabRecord], group: str, tag: str, rank: str | None
) -> bool:
    if rank is None:
        return False
    sources = [
        record for record in records
        if record.evidence_ranks[group].get(tag) == rank
    ]
    return bool(sources) and all(record.record_status == "draft" for record in sources)


def build_tag_analytics(records: list[LabRecord], taxonomy_path: Path) -> str:
    taxonomy = taxonomy_examples(taxonomy_path)
    counts: dict[str, Counter[str]] = {
        group: Counter(tag for record in records for tag in record.tags[group])
        for group in TAG_GROUPS
    }
    support: dict[tuple[str, str], list[LabRecord]] = defaultdict(list)
    for record in records:
        for group in TAG_GROUPS:
            for tag in record.tags[group]:
                support[(group, tag)].append(record)

    lines = [
        "# Tag analytics",
        "",
        f"Calculated from **{len(records)}** lab record(s). These are counts of records, not measures of mastery.",
        "",
        "## Evidence-rank distribution",
        "",
        "Ranks are record-level evidence judgments, not permanent capability claims. Draft-record values remain suggestions; missing ranks are left unranked.",
        "",
        "| Rank | Tag-rank assignments |",
        "| --- | ---: |",
    ]
    rank_counts = Counter(
        record.evidence_ranks[group][tag]
        for record in records
        for group in TAG_GROUPS
        for tag in record.tags[group]
        if tag in record.evidence_ranks[group]
    )
    total_occurrences = sum(len(record.tags[group]) for record in records for group in TAG_GROUPS)
    for rank in RANKS:
        lines.append(f"| {RANK_LABELS[rank]} | {rank_counts[rank]} |")
    lines.append(f"| Not ranked | {total_occurrences - sum(rank_counts.values())} |")

    for group in TAG_GROUPS:
        lines.extend(("", f"## {group.title()} tags", "", "| Tag | Lab records | Supporting labs |", "| --- | ---: | --- |"))
        for tag, count in sorted(counts[group].items(), key=lambda item: (-item[1], item[0])):
            links = ", ".join(record_link(record) for record in support[(group, tag)])
            lines.append(f"| `{tag}` | {count} | {links} |")
        if not counts[group]:
            lines.append("| _No tags recorded_ | 0 | — |")
        repeated = [tag for tag, count in counts[group].items() if count > 1]
        lines.extend(("", f"Repeated coverage (in 2+ labs): {', '.join(f'`{tag}`' for tag in sorted(repeated)) or 'none recorded yet'}."))
        unexplored = taxonomy[group] - set(counts[group])
        lines.append(
            "Taxonomy examples not yet recorded here: "
            + (", ".join(f"`{tag}`" for tag in sorted(unexplored)) or "none of the listed examples.")
        )
    lines.extend(
        (
            "",
            "Unexplored areas above mean only that no current lab record uses those example tags; they do not imply a lack of experience outside this atlas.",
            "",
            "Generated by [`generate_progress_views.py`](../scripts/generate_progress_views.py).",
            "",
        )
    )
    return "\n".join(lines)


def build_capability_matrix(records: list[LabRecord]) -> str:
    contexts = sorted({tag for record in records for tag in record.tags["context"]})
    rows = [(group, tag) for group in ("topic", "skill") for tag in sorted({tag for record in records for tag in record.tags[group]})]
    lines = [
        "# Capability matrix",
        "",
        "Each cell links records where a topic/skill and context co-occur. Rank shows the strongest rank recorded for the row tag in those labs; draft values are suggestions, and unranked cells are not scored.",
        "",
    ]
    if not rows:
        lines.extend(("No topic or skill tags are recorded yet.", ""))
        return "\n".join(lines)
    if not contexts:
        lines.extend(("No context tags are recorded, so there are no context columns to compare.", ""))
        return "\n".join(lines)
    lines.append("| Topic / skill | " + " | ".join(f"`{context}`" for context in contexts) + " |")
    lines.append("| " + " | ".join(["---"] * (len(contexts) + 1)) + " |")
    for group, tag in rows:
        cells = []
        for context in contexts:
            matching = [
                record for record in records
                if tag in record.tags[group] and context in record.tags["context"]
            ]
            if not matching:
                cells.append("—")
                continue
            ranked = [
                record.evidence_ranks[group][tag]
                for record in matching
                if tag in record.evidence_ranks[group]
            ]
            strongest = max(ranked, key=SEVERITY_ORDER.get) if ranked else None
            rank_phrase = _evidence_phrase(
                strongest,
                "draft" if _rank_is_draft(matching, group, tag, strongest) else "",
            )
            links = ", ".join(record_link(record) for record in matching)
            cells.append(f"{rank_phrase}: {links}")
        lines.append(f"| **{group.title()}:** `{tag}` | " + " | ".join(cells) + " |")
    lines.extend(
        (
            "",
            "A populated cell indicates co-occurrence in a record, not independent validation of capability. Ranks summarize only the explicitly recorded tag evidence.",
            "",
            "Generated by [`generate_progress_views.py`](../scripts/generate_progress_views.py).",
            "",
        )
    )
    return "\n".join(lines)


def _node_geometry(
    record_tags: dict[str, set[str]], counts: Counter[str]
) -> dict[str, tuple[float, float, float]]:
    positions: dict[str, tuple[float, float, float]] = {}
    x_positions = (145, 405, 665, 925)
    for group_index, group in enumerate(TAG_GROUPS):
        tags = sorted(
            record_tags[group],
            key=lambda tag: (-counts[f"{group}:{tag}"], tag),
        )
        for index, tag in enumerate(tags):
            radius = min(
                30.0,
                16.0 + 5.0 * (max(counts[f"{group}:{tag}"], 1) - 1) ** 0.5,
            )
            positions[f"{group}:{tag}"] = (
                x_positions[group_index],
                100 + index * 88,
                radius,
            )
    return positions


def build_capability_map(records: list[LabRecord]) -> tuple[str, str]:
    tag_labs: dict[str, set[str]] = {group: set() for group in TAG_GROUPS}
    tag_counts: Counter[str] = Counter()
    tag_ranks: dict[str, str | None] = {}
    support: dict[str, list[LabRecord]] = defaultdict(list)
    for record in records:
        for group in TAG_GROUPS:
            for tag in record.tags[group]:
                key = f"{group}:{tag}"
                tag_labs[group].add(tag)
                tag_counts[key] += 1
                support[key].append(record)
                rank = record.evidence_ranks[group].get(tag)
                if rank and (tag_ranks.get(key) is None or SEVERITY_ORDER[rank] > SEVERITY_ORDER[tag_ranks[key]]):
                    tag_ranks[key] = rank
                else:
                    tag_ranks.setdefault(key, None)

    positions = _node_geometry(tag_labs, tag_counts)
    edge_support: dict[tuple[str, str], set[str]] = defaultdict(set)
    for record in records:
        nodes = [
            (group, f"{group}:{tag}")
            for group in TAG_GROUPS
            for tag in record.tags[group]
        ]
        for left_index, (left_group, left) in enumerate(nodes):
            for right_group, right in nodes[left_index + 1:]:
                if left_group != right_group:
                    edge_support[tuple(sorted((left, right)))].add(record.record_id)

    height = max(370, 160 + max((len(tags) for tags in tag_labs.values()), default=0) * 88)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1070 {height}" role="img" aria-labelledby="title desc">',
        "<title id=\"title\">GCP Lab Atlas capability map</title>",
        "<desc id=\"desc\">Tag relationships by co-occurrence in lab records. Node size is record count and color is strongest recorded evidence rank.</desc>",
        '<rect width="1070" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:Arial,sans-serif;fill:#172033}.group{font-size:16px;font-weight:bold}.node-label{font-size:12px;text-anchor:middle}.legend{font-size:12px}.edge{stroke:#94a3b8;stroke-opacity:.4;stroke-width:1.5}</style>',
    ]
    for group_index, group in enumerate(TAG_GROUPS):
        svg.append(f'<text class="group" x="{(145,405,665,925)[group_index]}" y="34" text-anchor="middle">{html.escape(group.title())}</text>')
    for (left, right), record_ids in sorted(edge_support.items()):
        x1, y1, _ = positions[left]
        x2, y2, _ = positions[right]
        svg.append(
            f'<path class="edge" d="M {x1:.1f} {y1:.1f} C {(x1+x2)/2:.1f} {y1:.1f}, {(x1+x2)/2:.1f} {y2:.1f}, {x2:.1f} {y2:.1f}"><title>{html.escape(left)} ↔ {html.escape(right)} in {len(record_ids)} lab(s)</title></path>'
        )
    for group in TAG_GROUPS:
        for tag in sorted(tag_labs[group], key=lambda item: (-tag_counts[f"{group}:{item}"], item)):
            key = f"{group}:{tag}"
            x, y, radius = positions[key]
            rank = tag_ranks.get(key)
            color = RANK_COLORS[rank]
            svg.append(
                f'<g><title>{html.escape(tag)}: {tag_counts[key]} lab(s); {RANK_LABELS[rank] if rank else "not ranked"}</title>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{color}" stroke="#334155" stroke-width="1"/>'
                f'<text class="node-label" x="{x:.1f}" y="{y + radius + 15:.1f}">{html.escape(tag)}</text></g>'
            )
    legend_y = height - 25
    svg.append(f'<text class="legend" x="30" y="{legend_y}">Size = lab records. Color (strongest recorded tag rank):</text>')
    legend_x = 375
    for rank in (*RANKS, None):
        label = RANK_LABELS[rank] if rank else "Not ranked"
        svg.append(f'<circle cx="{legend_x}" cy="{legend_y - 4}" r="7" fill="{RANK_COLORS[rank]}" stroke="#334155"/>')
        svg.append(f'<text class="legend" x="{legend_x + 12}" y="{legend_y}">{label}</text>')
        legend_x += 150 if rank else 110
    svg.append("</svg>")

    markdown = [
        "# Capability map",
        "",
        "Relationships are derived from tags co-occurring in the same record. Node size is the number of supporting lab records; color is the strongest recorded per-tag evidence rank. Neither is a measure of permanent mastery.",
        "",
        "![Capability map generated from lab-record tags](capability-map.svg)",
        "",
        "## Nodes and supporting records",
        "",
        "| Group | Tag | Lab records | Strongest recorded rank | Supporting labs |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for group in TAG_GROUPS:
        for tag in sorted(tag_labs[group], key=lambda item: (-tag_counts[f"{group}:{item}"], item)):
            key = f"{group}:{tag}"
            rank = tag_ranks.get(key)
            phrase = _evidence_phrase(
                rank,
                "draft" if _rank_is_draft(support[key], group, tag, rank) else "",
            )
            markdown.append(
                f"| {group.title()} | `{tag}` | {tag_counts[key]} | {phrase} | "
                + ", ".join(record_link(record) for record in support[key])
                + " |"
            )
    if not any(tag_labs.values()):
        markdown.append("| — | _No tags recorded_ | 0 | Not ranked | — |")
    markdown.extend(("", "Generated by [`generate_progress_views.py`](../scripts/generate_progress_views.py).", ""))
    return "\n".join(markdown), "\n".join(svg)


def _timeline_event(record: LabRecord) -> tuple[str, ...]:
    events: list[str] = []
    if record.record_type == "project":
        events.append("Independent project")
    if record.milestones:
        events.extend(f"Milestone: {milestone}" for milestone in record.milestones)
    elif record.progress_status in ("completed", "majority-completed"):
        events.append(f"Progress checkpoint: {record.progress_status.replace('-', ' ')}")
    return tuple(events)


def build_learning_timeline(records: list[LabRecord]) -> str:
    selected = [(record, _timeline_event(record)) for record in records]
    selected = [(record, events) for record, events in selected if events]
    selected.sort(key=lambda item: (item[0].completed_on is None, item[0].completed_on or "", item[0].title.lower()))
    omitted = len(records) - len(selected)
    lines = [
        "# Learning timeline",
        "",
        "This view highlights records with an explicit milestone, independent-project designation, or a recorded completed/majority-completed progress checkpoint. It is not a list of every lab and does not equate lab completion with capability.",
        "",
    ]
    if not selected:
        lines.extend(("No milestone or project records meet the current inclusion rules.", ""))
    else:
        lines.extend(("| Date | Highlight | Record | Record status |", "| --- | --- | --- | --- |"))
        for record, events in selected:
            date_text = record.completed_on or "Date not recorded"
            for event in events:
                lines.append(f"| {date_text} | {event} | {record_link(record)} | {record.status_label} |")
    lines.extend(
        (
            "",
            f"**Not shown:** {omitted} record(s) without a milestone/project designation or a completed/majority-completed progress checkpoint.",
            "",
            "Dates and highlight labels come from the records; an absent date is intentionally not inferred. This is a record of learning activity, not proof of mastery.",
            "",
            "To feature an independent project, set `record_type: project` in its frontmatter. Add concise `milestones` for other meaningful events. Generated by [`generate_progress_views.py`](../scripts/generate_progress_views.py).",
            "",
        )
    )
    return "\n".join(lines)


def generate_outputs(root: Path = ROOT) -> dict[Path, str]:
    records = load_records(root / "labs")
    taxonomy = root / "TAXONOMY.md"
    capability_map, capability_svg = build_capability_map(records)
    return {
        root / "catalog" / "tag-analytics.md": build_tag_analytics(records, taxonomy),
        root / "catalog" / "capability-matrix.md": build_capability_matrix(records),
        root / "catalog" / "capability-map.md": capability_map,
        root / "catalog" / "capability-map.svg": capability_svg,
        root / "catalog" / "learning-timeline.md": build_learning_timeline(records),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if generated views are missing or out of date")
    args = parser.parse_args(argv)
    try:
        outputs = generate_outputs()
        if args.check:
            stale = [path.relative_to(ROOT) for path, content in outputs.items() if not path.exists() or path.read_text(encoding="utf-8") != content]
            if stale:
                print("Generated views are missing or out of date:", file=sys.stderr)
                for path in stale:
                    print(f"  {path}", file=sys.stderr)
                return 1
            print(f"Checked {len(outputs)} generated views; all are up to date.")
            return 0
        for path, content in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
        print(f"Generated {len(outputs)} progress views in catalog/.")
        return 0
    except (OSError, RecordError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

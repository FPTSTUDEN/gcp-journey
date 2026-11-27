# Scripts

## Create a lab record

Run `python scripts/create_lab.py` from the repository root. Enter the lab name, then enter the description one line at a time. Type `END` on its own line to finish the description. The script creates `labs/<slug>/lab.md` from [`labs/_template.md`](../labs/_template.md), plus appendable proof files: `command-history.md` for commands and outputs, and `observations.md` for manual observations and verification notes. It refuses to overwrite an existing lab folder. Redact secrets before adding evidence.

## Generate progress views

Run `python scripts/generate_progress_views.py` from the repository root to regenerate all Markdown indexes and the SVG capability map in [`catalog/`](../catalog). Run `python scripts/generate_progress_views.py --check` to validate that generated files are current without writing them.

The generator parses the optional `evidence_ranks` mapping in each lab record. Use `exposure`, `applied`, or `integrated` for explicitly recommended per-tag ranks; omit missing or uncertain values. Draft-record ranks are labeled as suggestions. Unranked tags remain unranked—counts alone never imply mastery.

Use `record_type: project` for independent project records and add concise `milestones` only for meaningful learning events. The timeline includes those entries and completed/majority-completed checkpoints, not every lab record.

Avoid making a custom application before the taxonomy has survived a few dozen labs.

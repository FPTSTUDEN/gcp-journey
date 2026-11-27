# Catalog

The lab records in [`labs/`](../labs) remain the source of truth. These generated views provide calculated overviews; they do not make claims of lasting mastery.

- [Tag analytics](tag-analytics.md): record counts, evidence-rank distribution, repeated coverage, and taxonomy examples not yet represented.
- [Capability matrix](capability-matrix.md): topic/skill and context intersections, with links to supporting records.
- [Capability map](capability-map.md): tag co-occurrence graph, sized by record count and colored by strongest recorded evidence rank.
- [Learning timeline](learning-timeline.md): notable checkpoints and projects rather than every lab equally.

Regenerate all views from the repository root with `python scripts/generate_progress_views.py`. Run `python scripts/generate_progress_views.py --check` to validate that the checked-in views match the current records. The generator uses only the Python standard library.

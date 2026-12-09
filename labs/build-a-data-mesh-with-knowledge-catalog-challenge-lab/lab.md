---
id: build-a-data-mesh-with-knowledge-catalog-challenge-lab
title: "Build a Data Mesh with Knowledge Catalog: Challenge Lab"
source_url: ""
completed_on: "2026-12-07"
record_status: draft # draft | reviewed
progress_status: completed # not-started | in-progress | partial | majority-completed | completed | not-verified
evidence_summary: observed # observed | reported | inferred | unverified
record_type: lab # lab | project
milestones: []
tags:
  topic:
    - data-mesh
    - data-governance
    - data-quality
    - iam
  skill:
    - catalog-management
    - access-control
    - data-quality-validation
  service:
    - dataplex
    - cloud-storage
    - bigquery
  context:
    - challenge-lab
evidence_ranks:
  dataplex: applied
  data-mesh: applied
  data-governance: applied
  data-quality: applied
  iam: applied
  cloud-storage: applied
  bigquery: applied
---

# Summary
Built a Knowledge Catalog (Dataplex) data mesh in `us-east1` with a lake (`sales-lake`), two regional zones (`raw-customer-zone`, `curated-customer-zone`), two attached assets (`customer-engagements` on Cloud Storage, `customer-orders` on BigQuery), a custom aspect type (`protected-customer-data-aspect`), least-privilege asset IAM (`roles/dataplex.dataWriter`), and an Auto Data Quality scan (`customer-orders-data-quality-job`).

## Progress conclusion
- **Observed:** Enabled required APIs; created `sales-lake`, `raw-customer-zone`, `curated-customer-zone`, `customer-engagements`, and `customer-orders`; created `protected-customer-data-aspect`; bound `roles/dataplex.dataWriter` to User 2 on `customer-engagements`; uploaded `dq-customer-orders.yaml` to Cloud Storage; created and triggered `customer-orders-data-quality-job` (`state: PENDING`).
- **Reported:** User accepted Cloud Terms of Service in the Console, manually attached `Protected Customer Data Aspect` (`Yes` for both flags) to `Raw Customer Zone` in the Console, and confirmed the lab finished.
- **Unverified:** Final completion state of `customer-orders-data-quality-job` after `PENDING`.

## Evidence collected
- `command-history.md` — `gcloud` commands for Tasks 1–5
- `observations.md` — observed vs. user-reported outcomes
- `aspect-template.json` — metadata template for `protected-customer-data-aspect`
- `dq-customer-orders.yaml` — Auto Data Quality specification file

## Takeaway
- `gcloud dataplex aspect-types create` requires `name` at the template root and `index` on each `enumValues` entry.
- `gcloud dataplex entries update` on `@dataplex` for a zone returned 403/not-found; attaching the aspect to the zone worked via the Console UI.
- IAM bindings for least-privilege asset access are attached to the asset resource (`customer-engagements`), not to the user.

## Questions or gaps
- None blocking; only the final post-`PENDING` status of `customer-orders-data-quality-job` was not re-checked.

## My decision / correction
<!-- Note what you accepted, changed, or rejected from the AI recommendations. -->

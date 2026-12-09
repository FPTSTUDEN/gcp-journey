# Observations

## Directly Observed
- `gcloud config set project` and `gcloud services enable` succeeded after accepting the Cloud Terms of Service in the Console.
- `sales-lake`, `raw-customer-zone`, `curated-customer-zone`, `customer-engagements`, and `customer-orders` were created in `us-east1` via `gcloud dataplex`.
- `protected-customer-data-aspect` was created in `us-east1` via `gcloud dataplex aspect-types create` (required `name` at the template root and `index` on each `enumValues` entry).
- `gcloud dataplex entries update` on the `raw-customer-zone` `@dataplex` entry returned 403/not-found, and `gcloud dataplex entries search` returned no entry for `raw-customer-zone`.
- `roles/dataplex.dataWriter` was bound to User 2 on `customer-engagements` via `gcloud dataplex assets add-iam-policy-binding`.
- `dq-customer-orders.yaml` was uploaded to the `*-dq-config` Cloud Storage bucket via `gcloud storage cp`.
- `customer-orders-data-quality-job` was created and triggered (`state: PENDING`) via `gcloud dataplex datascans`.
- `student-04-ca74f025359c@qwiklabs.net` was revoked at the end of the lab.

## User-Reported
- The user accepted the Cloud Terms of Service in the Console.
- The user manually attached `Protected Customer Data Aspect` (`Yes` for both flags) to `Raw Customer Zone` in the Console.
- The user confirmed the lab was finished.

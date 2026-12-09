# Command History

Concise log of the `gcloud` commands run for this lab (in `us-east1`):

```powershell
# Task 1: Set project, enable APIs, create lake, zones, and assets
$PROJECT_ID = "<PROJECT_ID>"
$REGION = "us-east1"

gcloud config set project $PROJECT_ID

gcloud services enable dataplex.googleapis.com dataproc.googleapis.com bigquery.googleapis.com storage.googleapis.com

gcloud dataplex lakes create sales-lake `
  --location=$REGION `
  --display-name="Sales Lake"

gcloud dataplex zones create raw-customer-zone `
  --lake=sales-lake `
  --location=$REGION `
  --type=RAW `
  --resource-location-type=SINGLE_REGION `
  --display-name="Raw Customer Zone"

gcloud dataplex zones create curated-customer-zone `
  --lake=sales-lake `
  --location=$REGION `
  --type=CURATED `
  --resource-location-type=SINGLE_REGION `
  --display-name="Curated Customer Zone"

gcloud dataplex assets create customer-engagements `
  --lake=sales-lake `
  --zone=raw-customer-zone `
  --location=$REGION `
  --display-name="Customer Engagements" `
  --resource-type=STORAGE_BUCKET `
  --resource-name="projects/$PROJECT_ID/buckets/$PROJECT_ID-customer-online-sessions"

gcloud dataplex assets create customer-orders `
  --lake=sales-lake `
  --zone=curated-customer-zone `
  --location=$REGION `
  --display-name="Customer Orders" `
  --resource-type=BIGQUERY_DATASET `
  --resource-name="projects/$PROJECT_ID/datasets/customer_orders"

# Task 2: Create aspect type (zone aspect attached manually in Console)
gcloud dataplex aspect-types create protected-customer-data-aspect `
  --location=$REGION `
  --display-name="Protected Customer Data Aspect" `
  --metadata-template-file-name="aspect-template.json"

# Task 3: Assign least-privilege IAM role on Customer Engagements asset
gcloud dataplex assets add-iam-policy-binding customer-engagements `
  --lake=sales-lake `
  --zone=raw-customer-zone `
  --location=$REGION `
  --member="user:<USER_2_EMAIL>" `
  --role="roles/dataplex.dataWriter"

# Task 4: Upload data quality specification to Cloud Storage
gcloud storage cp "dq-customer-orders.yaml" "gs://$PROJECT_ID-dq-config/dq-customer-orders.yaml"

# Task 5: Create and run Auto Data Quality scan
gcloud dataplex datascans create data-quality customer-orders-data-quality-job `
  --location=$REGION `
  --data-source-resource="//bigquery.googleapis.com/projects/$PROJECT_ID/datasets/customer_orders/tables/ordered_items" `
  --data-quality-spec-file="dq-customer-orders.yaml"

gcloud dataplex datascans run customer-orders-data-quality-job --location=$REGION
```

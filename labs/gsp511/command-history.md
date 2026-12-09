# Lab Session History — GSP511

- Set active `gcloud` project to `[REDACTED_PROJECT_ID]` and verified only the `default` VPC existed initially.
- Created custom VPC `griffin-dev-vpc` with subnets `griffin-dev-wp` (`192.168.16.0/20`) and `griffin-dev-mgmt` (`192.168.32.0/20`) in `us-east4`.
- Created custom VPC `griffin-prod-vpc` with subnets `griffin-prod-wp` (`192.168.48.0/20`) and `griffin-prod-mgmt` (`192.168.64.0/20`) in `us-east4`.
- Created SSH ingress firewall rules (`griffin-dev-allow-ssh`, `griffin-prod-allow-ssh`) allowing `tcp:22` on both VPCs.
- Created dual-NIC bastion host `griffin-bastion` (`e2-medium` in `us-east4-a`) attached to `griffin-dev-mgmt` and `griffin-prod-mgmt` (with `no-address` on the second interface after fixing PowerShell quoting); verified `RUNNING` status.
- Created Cloud SQL MySQL 8.0 instance `griffin-dev-db` (`db-f1-micro` in `us-east4`); verified `RUNNABLE` status.
- Attempted `gcloud sql connect` with piped SQL, which failed because `cloud-sql-proxy` was not installed in local `PATH`; created database `wordpress` and user `[REDACTED_DB_USER]` via `gcloud sql databases create` and `gcloud sql users create` instead.
- Created 2-node GKE cluster `griffin-dev` (`e2-standard-4`, `us-east4-a`) in `griffin-dev-vpc` / `griffin-dev-wp`; verified `RUNNING` status and kubeconfig generation.
- Applied `labs/gsp511/wp-k8s/wp-env.yaml` (`wordpress-volumeclaim` PVC and `database` secret created).
- Created service account key `key.json` for `cloud-sql-proxy@[REDACTED_PROJECT_ID].iam.gserviceaccount.com` and stored it in Kubernetes secret `cloudsql-instance-credentials`.
- Updated `labs/gsp511/wp-k8s/wp-deployment.yaml` with Cloud SQL connection name `[REDACTED_PROJECT_ID]:us-east4:griffin-dev-db` and applied `wp-deployment.yaml` and `wp-service.yaml`; verified WordPress pod `2/2 Running` and `LoadBalancer` external IP `[REDACTED_IP]`.
- Created Cloud Monitoring uptime check `[REDACTED_UPTIME_ID]` targeting `[REDACTED_IP]` (after quoting `--resource-labels` for PowerShell).
- Granted `roles/monitoring.editor` to `[REDACTED_ACCOUNT_2]` on `[REDACTED_PROJECT_ID]` with `--condition=None`.

---
id: gsp511
title: "WordPress on GKE with Cloud SQL, Custom VPCs, and Monitoring"
source_url: ""
completed_on: "2026-12-01"
record_status: draft
progress_status: completed
evidence_summary: observed
record_type: lab
milestones: []
tags:
  topic:
    - networking
    - containers
    - data-storage
    - observability
    - iam
  skill:
    - configuration
    - deployment
    - troubleshooting
  service:
    - vpc-networking
    - compute-engine
    - cloud-sql
    - gke
    - cloud-monitoring
    - cloud-iam
  context:
    - network-connectivity
    - cluster-management
    - resource-permissions
evidence_ranks:
  networking: 2
  containers: 2
  data-storage: 2
  observability: 2
  iam: 2
  configuration: 2
  deployment: 2
  troubleshooting: 2
  vpc-networking: 2
  compute-engine: 2
  cloud-sql: 2
  gke: 2
  cloud-monitoring: 2
  cloud-iam: 2
  network-connectivity: 2
  cluster-management: 2
  resource-permissions: 2
---

# Summary
Provisioned development and production custom VPCs, a dual-NIC bastion host, a Cloud SQL MySQL 8.0 instance, and a 2-node GKE cluster running WordPress with a Cloud SQL Proxy sidecar, exposed via a LoadBalancer, monitored with an uptime check, and shared with an additional engineer via IAM.

## Progress conclusion
- **Observed**: All 9 tasks were executed and verified via `gcloud` and `kubectl` outputs (VPCs, subnets, firewall rules, `griffin-bastion` `RUNNING`, `griffin-dev-db` `RUNNABLE` with `wordpress` DB and user, `griffin-dev` GKE cluster `RUNNING`, WordPress pod `2/2 Running`, LoadBalancer IP assigned, uptime check created, and `roles/monitoring.editor` IAM binding updated).
- **Reported**: Learner confirmed HTTP access to the WordPress installer succeeded and all Qwiklabs "Check my progress" checks passed.
- **Unverified**: None.

## Evidence collected
- [command-history.md](command-history.md): Chronological record of all `gcloud` and `kubectl` commands, outputs, and troubleshooting steps (redacted).
- [wp-env.yaml](wp-k8s/wp-env.yaml) and [wp-deployment.yaml](wp-k8s/wp-deployment.yaml): Kubernetes manifests used for PVC, secrets, and WordPress + Cloud SQL Proxy deployment.

## Takeaway
- `gcloud sql databases create` and `gcloud sql users create` can provision the database and user directly when `cloud-sql-proxy` is not installed locally for `gcloud sql connect`.
- In PowerShell (`pwsh`), comma-separated flag values like `--network-interface` and `--resource-labels` must be quoted so they are not split into arrays.

## Questions or gaps
- Proposed new `service` tag: `cloud-sql` (not yet in `TAXONOMY.md`).

## My decision / correction
*(Pending learner review.)*

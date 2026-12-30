# S1 development origin infrastructure

This standalone staging root has no live backend or deployment integration.
From a clean disposable copy run Terraform init with -backend=false, then
terraform validate and terraform test. The tests use a mock Google provider.
No credentials, live plan or apply are required. Keep real state in a separate
protected backend if deployment is later approved.

Use a new isolated project with an s1- prefix and a unique namespace.
Verify the project identity independently. Never import or reuse existing
pilot, laboratory, approval or recovery resources. Do not rotate a namespace
to retry a failed operation. Retain all historical decisions and evidence.

The Owner publisher can only create and read approvals. The origin worker
can read approvals, create and read journal records, and list, create and read
primary and recovery objects. Listing is scoped to the entire dedicated bucket.
Neither account can overwrite data through these grants. Both start disabled.
The current pilot retains its own configuration and receives no grants here.

Before activation verify effective inherited permissions, default project
roles, service agents, impersonation, access to state and deployment authority.
Remove unexpected writers through a separately reviewed change. Versioning
and seven-day soft deletion support recovery. Neither enforces immutability.
Require independent custody, deny deletion and replacement, and retain the
journal and approvals across all renewals. Review costs and retention before
provisioning. Do not enable either identity until the checks are evidenced.

Reconcile legacy history even with fresh buckets. Pin the new binding and
review the historical decision before issuing any permit. Use the private
origin_worker.dispatch path documented in tools/scientific_transients.
Later campaign updates need a separate reviewed handoff for generation-bound
replacement. This module grants no such permission and creates no runtime.

mock_provider "google" {
  override_during = plan
}

variables {
  project   = "s1-laboratory"
  namespace = "0123456789abcdef"
}

run "isolated" {
  command = apply
  assert {
    condition = alltrue([
      for k, g in local.grants :
      google_storage_bucket_iam_member.access[k].bucket == google_storage_bucket.store[g[0]].name &&
      google_storage_bucket_iam_member.access[k].member == "serviceAccount:${google_service_account.actor[g[1]].email}" &&
      google_storage_bucket_iam_member.access[k].role == google_project_iam_custom_role.access[g[2]].name
    ])
    error_message = "The planned member, role or bucket differs from the grant matrix."
  }
  assert {
    condition = length(google_storage_bucket.store) == 4 && alltrue([
      for key, b in google_storage_bucket.store :
      b.name == "s1-0123456789abcdef-${key}" && b.uniform_bucket_level_access &&
      b.public_access_prevention == "enforced" && b.versioning[0].enabled &&
      !b.force_destroy && b.soft_delete_policy[0].retention_duration_seconds == 604800
    ])
    error_message = "Bucket isolation or recovery changed."
  }
  assert {
    condition = length(google_service_account.actor) == 2 && alltrue([
      for k, a in google_service_account.actor : a.disabled && a.account_id == "s1-0123456789abcdef-${k}"
    ])
    error_message = "Actors must start disabled."
  }
  assert {
    condition = length(google_storage_bucket_iam_member.access) == 5 && toset([
      for grant in values(local.grants) : join("/", grant)
    ]) == toset(["approvals/owner/append", "approvals/worker/read", "journal/worker/append", "primary/worker/origin", "recovery/worker/origin"])
    error_message = "Unexpected role binding."
  }
  assert {
    condition = alltrue([
      for k, r in google_project_iam_custom_role.access :
      toset(r.permissions) == toset({
        read   = ["storage.objects.get"]
        append = ["storage.objects.get", "storage.objects.create"]
        origin = ["storage.objects.get", "storage.objects.create", "storage.objects.list"]
      }[k])
    ])
    error_message = "Role permissions differ."
  }
}

run "reject_alias" {
  command = plan
  variables {
    namespace = "existing-pilot"
  }
  expect_failures = [var.namespace]
}

run "reject_shared_project" {
  command = plan
  variables {
    project = "shared-pilot"
  }
  expect_failures = [var.project]
}

terraform {
  required_version = ">= 1.14.4, < 2.0.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.23"
    }
  }
}

variable "project" {
  type = string
  validation {
    condition     = can(regex("^s1-[a-z0-9-]{2,26}[a-z0-9]$", var.project))
    error_message = "Use an isolated project ID."
  }
}

variable "namespace" {
  type = string
  validation {
    condition     = can(regex("^[a-f0-9]{16}$", var.namespace))
    error_message = "Supply a fresh 16-digit lowercase hex namespace."
  }
}

locals {
  prefix = "s1-${var.namespace}"
  permissions = {
    read   = ["storage.objects.get"]
    append = ["storage.objects.get", "storage.objects.create"]
    origin = ["storage.objects.get", "storage.objects.create", "storage.objects.list"]
  }
  grants = {
    approvals_owner  = ["approvals", "owner", "append"]
    approvals_worker = ["approvals", "worker", "read"]
    journal_worker   = ["journal", "worker", "append"]
    primary_worker   = ["primary", "worker", "origin"]
    recovery_worker  = ["recovery", "worker", "origin"]
  }
}

resource "google_service_account" "actor" {
  for_each   = toset(["owner", "worker"])
  project    = var.project
  account_id = "${local.prefix}-${each.key}"
  disabled   = true
  lifecycle {
    prevent_destroy = true
  }
}

resource "google_storage_bucket" "store" {
  for_each                    = toset(["approvals", "journal", "primary", "recovery"])
  project                     = var.project
  name                        = "${local.prefix}-${each.key}"
  location                    = "EUROPE-WEST1"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  versioning {
    enabled = true
  }
  soft_delete_policy {
    retention_duration_seconds = 604800
  }
  lifecycle {
    prevent_destroy = true
  }
}

resource "google_project_iam_custom_role" "access" {
  for_each    = local.permissions
  project     = var.project
  role_id     = "s1_${var.namespace}_${each.key}"
  title       = "S1 ${each.key} ${var.namespace}"
  permissions = each.value
}

resource "google_storage_bucket_iam_member" "access" {
  for_each = local.grants
  bucket   = google_storage_bucket.store[each.value[0]].name
  member   = "serviceAccount:${google_service_account.actor[each.value[1]].email}"
  role     = google_project_iam_custom_role.access[each.value[2]].name
}

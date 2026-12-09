terraform {
  required_version = ">= 1.9, < 2.0"
  # State ở bucket riêng có versioning (#391), tạo tay một lần bằng gcloud vì backend
  # không thể nằm trong chính cấu hình nó quản lý.
  backend "gcs" {
    bucket = "haido-data-tfstate"
    prefix = "haido-data"
  }
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 7.0, < 8.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = "asia-southeast1"
}

variable "project_id" { type = string }
variable "bucket_prefix" { type = string }
variable "billing_account" {
  type    = string
  default = ""
}
variable "budget_currency" {
  description = "Must match the billing account currency (gcloud billing accounts describe)."
  type        = string
  default     = "USD"
}
variable "budget_units" {
  description = "Monthly alert threshold in budget_currency (about USD 50)."
  type        = string
  default     = "50"
}
variable "github_repository" {
  type    = string
  default = "Dyuedu/HaiDoIT"
}

locals {
  services = toset(["storage.googleapis.com", "bigquery.googleapis.com", "dataproc.googleapis.com",
    "dataprocrm.googleapis.com", "compute.googleapis.com", "iam.googleapis.com", "iamcredentials.googleapis.com",
  "sts.googleapis.com", "logging.googleapis.com", "billingbudgets.googleapis.com"])
}

resource "google_project_service" "apis" {
  for_each           = local.services
  service            = each.value
  disable_on_destroy = false
}

resource "google_service_account" "pipeline" {
  account_id   = "haido-pipeline"
  display_name = "HaiDo pipeline submitter and warehouse runner"
  depends_on   = [google_project_service.apis]
}
resource "google_service_account" "spark" {
  account_id   = "haido-spark"
  display_name = "HaiDo Spark batch execution"
  depends_on   = [google_project_service.apis]
}
resource "google_service_account" "uploader" {
  account_id   = "haido-uploader"
  display_name = "Create/read bronze; no delete or overwrite"
  depends_on   = [google_project_service.apis]
}

resource "google_storage_bucket" "bronze" {
  name                        = "${var.bucket_prefix}-bronze"
  location                    = "asia-southeast1"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  versioning { enabled = true }
  depends_on = [google_project_service.apis]
}
resource "google_storage_bucket" "artifacts" {
  name                        = "${var.bucket_prefix}-artifacts"
  location                    = "asia-southeast1"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  lifecycle_rule {
    condition {
      age            = 7
      matches_prefix = ["benchmark/"]
    }
    action { type = "Delete" }
  }
  depends_on = [google_project_service.apis]
}
resource "google_storage_bucket_iam_member" "bronze_read" {
  for_each = {
    pipeline = google_service_account.pipeline.email
    uploader = google_service_account.uploader.email
    spark    = google_service_account.spark.email
  }
  bucket = google_storage_bucket.bronze.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${each.value}"
}
resource "google_storage_bucket_iam_member" "bronze_create" {
  for_each = {
    pipeline = google_service_account.pipeline.email
    uploader = google_service_account.uploader.email
  }
  bucket = google_storage_bucket.bronze.name
  role   = "roles/storage.objectCreator"
  member = "serviceAccount:${each.value}"
}
# pyarrow GcsFileSystem đọc metadata bucket (storage.buckets.get) trước khi ghi.
resource "google_storage_bucket_iam_member" "bronze_bucket_reader" {
  for_each = {
    pipeline = google_service_account.pipeline.email
    uploader = google_service_account.uploader.email
    spark    = google_service_account.spark.email
  }
  bucket = google_storage_bucket.bronze.name
  role   = "roles/storage.legacyBucketReader"
  member = "serviceAccount:${each.value}"
}
resource "google_storage_bucket_iam_member" "artifacts_bucket_reader" {
  for_each = {
    pipeline = google_service_account.pipeline.email
    spark    = google_service_account.spark.email
  }
  bucket = google_storage_bucket.artifacts.name
  role   = "roles/storage.legacyBucketReader"
  member = "serviceAccount:${each.value}"
}
resource "google_storage_bucket_iam_member" "artifacts" {
  for_each = {
    pipeline = google_service_account.pipeline.email
    spark    = google_service_account.spark.email
  }
  bucket = google_storage_bucket.artifacts.name
  role   = "roles/storage.objectUser"
  member = "serviceAccount:${each.value}"
}

resource "google_bigquery_dataset" "raw" {
  dataset_id                 = "haido_raw"
  location                   = "asia-southeast1"
  delete_contents_on_destroy = false
  depends_on                 = [google_project_service.apis]
}
resource "google_bigquery_dataset_iam_member" "raw_editor" {
  dataset_id = google_bigquery_dataset.raw.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.pipeline.email}"
}
resource "google_project_iam_member" "pipeline_roles" {
  for_each = toset(["roles/bigquery.user", "roles/dataproc.serverlessEditor", "roles/serviceusage.serviceUsageConsumer"])
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.pipeline.email}"
}
resource "google_project_iam_member" "spark_roles" {
  # Dataproc Serverless đòi role Dataproc Worker (dataproc.agents.*, dataproc.tasks.*) cho SA chạy batch.
  for_each = toset(["roles/dataproc.serverlessNode", "roles/dataproc.worker", "roles/logging.logWriter"])
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.spark.email}"
}
resource "google_service_account_iam_member" "submit_as_spark" {
  service_account_id = google_service_account.spark.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_compute_network" "spark" {
  name                    = "haido-spark"
  auto_create_subnetworks = false
  depends_on              = [google_project_service.apis]
}
resource "google_compute_subnetwork" "spark" {
  name                     = "haido-spark"
  ip_cidr_range            = "10.82.0.0/24"
  network                  = google_compute_network.spark.id
  private_ip_google_access = true
}
resource "google_compute_firewall" "spark_internal" {
  name                    = "haido-spark-internal"
  network                 = google_compute_network.spark.name
  source_ranges           = [google_compute_subnetwork.spark.ip_cidr_range]
  target_service_accounts = [google_service_account.spark.email]
  allow { protocol = "tcp" }
  allow { protocol = "udp" }
  allow { protocol = "icmp" }
}
resource "google_compute_subnetwork_iam_member" "spark_network" {
  for_each = {
    pipeline = google_service_account.pipeline.email
    spark    = google_service_account.spark.email
  }
  subnetwork = google_compute_subnetwork.spark.name
  role       = "roles/compute.networkUser"
  member     = "serviceAccount:${each.value}"
}

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "haido-github"
  depends_on                = [google_project_service.apis]
}
resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github"
  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
  }
  attribute_condition = "assertion.repository == '${var.github_repository}' && assertion.ref == 'refs/heads/main'"
  oidc { issuer_uri = "https://token.actions.githubusercontent.com" }
}
resource "google_service_account_iam_member" "github" {
  service_account_id = google_service_account.pipeline.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${var.github_repository}"
}

resource "google_billing_budget" "learning" {
  count           = var.billing_account == "" ? 0 : 1
  billing_account = var.billing_account
  display_name    = "HaiDo learning target ~USD 50 (alert only)"
  budget_filter { projects = ["projects/${data.google_project.current.number}"] }
  amount {
    specified_amount {
      currency_code = var.budget_currency
      units         = var.budget_units
    }
  }
  dynamic "threshold_rules" {
    for_each = [0.5, 0.8, 1.0]
    content { threshold_percent = threshold_rules.value }
  }
  depends_on = [google_project_service.apis]
}
data "google_project" "current" { project_id = var.project_id }

output "bronze_bucket" { value = google_storage_bucket.bronze.name }
output "artifact_bucket" { value = google_storage_bucket.artifacts.name }
output "pipeline_service_account" { value = google_service_account.pipeline.email }
output "spark_service_account" { value = google_service_account.spark.email }
output "spark_subnetwork" { value = google_compute_subnetwork.spark.id }
output "github_identity_provider" { value = google_iam_workload_identity_pool_provider.github.name }

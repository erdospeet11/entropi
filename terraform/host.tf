locals {
  repo_root  = abspath("${path.module}/..")
  models_dir = coalesce(var.models_dir, "${local.repo_root}/models")
}

data "external" "host" {
  program = ["python3", "${path.module}/scripts/host-facts.py"]

  query = {
    models_dir = local.models_dir
    gguf_name  = var.gguf_filename
  }
}

check "deploy_host" {
  assert {
    condition     = data.external.host.result.hostname == var.expected_hostname
    error_message = "This Terraform describes host ${var.expected_hostname}, not ${data.external.host.result.hostname}."
  }

  assert {
    condition     = data.external.host.result.os_name == var.expected_os_name
    error_message = "This Terraform describes ${var.expected_os_name}, not ${data.external.host.result.os_name}."
  }

  assert {
    condition     = data.external.host.result.os_version == var.expected_os_version
    error_message = "This Terraform describes OS version ${var.expected_os_version}, not ${data.external.host.result.os_version}."
  }

  assert {
    condition     = data.external.host.result.arch == var.expected_arch
    error_message = "This Terraform describes ${var.expected_arch}, not ${data.external.host.result.arch}."
  }

  assert {
    condition     = data.external.host.result.runtime == "podman"
    error_message = "The deploy host runs Podman. Install Podman before planning or applying."
  }
}

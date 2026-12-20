output "host" {
  description = "The machine Terraform will deploy to, read from the live host during plan."
  value = {
    hostname        = data.external.host.result.hostname
    os              = data.external.host.result.os_pretty
    arch            = data.external.host.result.arch
    cpu_model       = data.external.host.result.cpu_model
    cpus            = data.external.host.result.cpus
    memory_mib      = data.external.host.result.memory_mib
    runtime         = data.external.host.result.runtime
    runtime_version = data.external.host.result.runtime_version
  }
}

output "api_url" {
  description = "FastAPI URL on the deploy host."
  value       = "http://127.0.0.1:${var.api_port}/"
}

output "llama_url" {
  description = "llama-server URL on the deploy host."
  value       = "http://127.0.0.1:${var.llama_port}/"
}

output "weights" {
  description = "GGUF location on the host. The file is mounted into the runner and is never copied into the image."
  value = {
    path    = data.external.host.result.weights_path
    present = data.external.host.result.weights_present
  }
}

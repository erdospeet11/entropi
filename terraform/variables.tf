variable "expected_hostname" {
  description = "Hostname of the machine this stack is allowed to deploy to."
  type        = string
  default     = "fedora"
}

variable "expected_os_name" {
  description = "OS name from /etc/os-release on the deploy host."
  type        = string
  default     = "Fedora Linux"
}

variable "expected_os_version" {
  description = "OS version from /etc/os-release on the deploy host."
  type        = string
  default     = "43"
}

variable "expected_arch" {
  description = "CPU architecture of the deploy host."
  type        = string
  default     = "x86_64"
}

variable "models_dir" {
  description = "Host directory that holds the GGUF. Weights stay on the host, outside the image and outside git."
  type        = string
  default     = null
}

variable "gguf_filename" {
  description = "GGUF file name inside models_dir. The llama.cpp container mounts this directory at /models."
  type        = string
  default     = "model.gguf"
}

variable "podman_uid" {
  description = "UID that owns the rootless Podman socket on the deploy host."
  type        = string
  default     = "1000"
}

variable "api_port" {
  description = "Host port for the FastAPI process. Bound to 127.0.0.1."
  type        = number
  default     = 8000
}

variable "llama_port" {
  description = "Host port for llama-server. Bound to 127.0.0.1."
  type        = number
  default     = 8080
}

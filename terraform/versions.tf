terraform {
  required_version = ">= 1.5.0"

  required_providers {
    podman = {
      source  = "blechschmidt/podman"
      version = "0.5.3"
    }
    external = {
      source  = "hashicorp/external"
      version = "~> 2.3"
    }
  }
}
